// written by bastiaan konings schuiling 2008 - 2014
// this work is public domain. the code is undocumented, scruffy, untested, and should generally not be used for anything important.
// i do not offer support, so don't ask. to be used for inspiration :)

#ifndef _HPP_THREAD
#define _HPP_THREAD

#include "defines.hpp"

#include "types/messagequeue.hpp"
#include "types/lockable.hpp"

#include "boost/thread.hpp"

namespace blunted {

  enum e_ThreadState {
    e_ThreadState_Idle,
    e_ThreadState_Sleeping,
    e_ThreadState_Busy,
    e_ThreadState_Exiting
  };

  class Thread {

    public:
      Thread() {
      }

      virtual ~Thread() {
      }

      e_ThreadState GetState() { // ATOMIC
        state.Lock();
        e_ThreadState curstate = state.data;
        state.Unlock();
        return curstate;
      }

      void SetState(e_ThreadState newState) { // ATOMIC
        state.Lock();
        state.data = newState;
        state.Unlock();
      }


      // --- USE WITH CARE: USER LOCKING RESPONSIBILITY

      void LockState() {
        state.Lock();
      }

      e_ThreadState GetState_NoLock() {
        return state.data;
      }

      void SetState_NoLock(e_ThreadState newState) {
        state.data = newState;
      }

      void UnlockState() {
        state.Unlock();
      }

      // --- /CARE


      void Run() {
#ifdef __APPLE__
        // macOS gives secondary threads only 512 KiB of stack; Linux gives 8 MiB.
        boost::thread::attributes attrs;
        attrs.set_stack_size(8 * 1024 * 1024);
        thread = boost::thread(attrs, boost::ref( *this ));
#else
        thread = boost::thread(boost::ref( *this ));
#endif
      }

      // Runs operator()() on the process main thread instead of a new thread.
      // macOS (Cocoa) only allows windows and event handling there.
      // Elsewhere it is the same as Run().
      void RunOnMainThread();
      void JoinMainThread();

      void Join() {
        thread.join();
      }

      // thread main loop
      virtual void operator()() = 0;

      // The browser's main thread may not block: there the main thread runner calls this once per
      // animation frame instead of operator()(), until it returns false. A thread that is
      // meant for the main thread overrides it; the default runs the whole loop at once.
      virtual bool StepOnMainThread(bool first) { (*this)(); return false; }

      MessageQueue < boost::intrusive_ptr<Command> > messageQueue;

      boost::thread thread;

    protected:
      Lockable<e_ThreadState> state;

  };


#if defined(__APPLE__) || defined(__EMSCRIPTEN__)
  // The main thread serves Thread objects submitted with RunOnMainThread().
  // main() starts the game on a secondary thread and calls Serve().
  class MainThreadRunner {
    public:
      static MainThreadRunner &Get() {
        static MainThreadRunner instance;
        return instance;
      }

      void Submit(Thread *t) {
        boost::mutex::scoped_lock lock(mutex);
        pending = t;
        done = false;
        cond.notify_all();
      }

      void WaitDone() {
        boost::mutex::scoped_lock lock(mutex);
        while (!done) cond.wait(lock);
      }

      void SignalExit() {
        boost::mutex::scoped_lock lock(mutex);
        exiting = true;
        cond.notify_all();
      }

      // Call from the main thread. Returns when SignalExit() is called.
      void Serve() {
        while (true) {
          Thread *t = 0;
          {
            boost::mutex::scoped_lock lock(mutex);
            while (!pending && !exiting) cond.wait(lock);
            if (!pending) return;
            t = pending;
            pending = 0;
          }
          (*t)();
          boost::mutex::scoped_lock lock(mutex);
          done = true;
          cond.notify_all();
        }
      }

      // Browser: call once per animation frame, never blocks for long. Returns false once
      // SignalExit() was called and nothing is left to run.
      bool Pump() {
        if (!current) {
          boost::mutex::scoped_lock lock(mutex);
          if (!pending) return !exiting;
          current = pending;
          pending = 0;
          firstStep = true;
        }
        bool more = current->StepOnMainThread(firstStep);
        firstStep = false;
        if (!more) {
          boost::mutex::scoped_lock lock(mutex);
          current = 0;
          done = true;
          cond.notify_all();
        }
        return true;
      }

    private:
      MainThreadRunner() : pending(0), current(0), firstStep(false), done(true), exiting(false) {}
      boost::mutex mutex;
      boost::condition_variable cond;
      Thread *pending;
      Thread *current;
      bool firstStep;
      bool done;
      bool exiting;
  };

  inline void Thread::RunOnMainThread() { MainThreadRunner::Get().Submit(this); }
  inline void Thread::JoinMainThread() { MainThreadRunner::Get().WaitDone(); }
#else
  inline void Thread::RunOnMainThread() { Run(); }
  inline void Thread::JoinMainThread() { Join(); }
#endif

  // messages

  class Message_Shutdown : public Command {

    public:
      Message_Shutdown() : Command("shutdown") {};

    protected:
      virtual bool Execute(void *caller = NULL) {
        return false;
      }

  };

}

#endif
