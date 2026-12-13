// written by bastiaan konings schuiling 2008 - 2014
// this work is public domain. the code is undocumented, scruffy, untested, and should generally not be used for anything important.
// i do not offer support, so don't ask. to be used for inspiration :)

#include "button.hpp"

#include "SDL2/SDL2_rotozoom.h"

namespace blunted {

  Gui2Button::Gui2Button(Gui2WindowManager *windowManager, const std::string &name, float x_percent, float y_percent, float width_percent, float height_percent, const std::string &caption) : Gui2View(windowManager, name, x_percent, y_percent, width_percent, height_percent) {

    isSelectable = true;

    color = windowManager->GetStyle()->GetColor(e_DecorationType_Bright1);

    int x, y, w, h;
    windowManager->GetCoordinates(x_percent, y_percent, width_percent, height_percent, x, y, w, h);
    image = windowManager->CreateImage2D(name, w, h, true);

    captionView = new Gui2Caption(windowManager, name + "caption", 1.2, 0.3, width_percent, height_percent - 0.6, caption);
    this->AddView(captionView);
    captionView->Show();

    fadeOutTime_ms = 200;
    fadeOut_ms = fadeOutTime_ms;

    toggleable = false;
    toggled = false;
    active = true;
    captionLook = -1;

    Redraw();
  }

  Gui2Button::~Gui2Button() {
  }

  void Gui2Button::GetImages(std::vector < boost::intrusive_ptr<Image2D> > &target) {
    target.push_back(image);
    Gui2View::GetImages(target);
  }

  void Gui2Button::Process() {
    //printf("gui2button %s :: processing\n", name.c_str());
    if (fadeOut_ms <= fadeOutTime_ms) {
      fadeOut_ms += windowManager->GetTimeStep_ms();
      if (!IsFocussed() && fadeOut_ms <= fadeOutTime_ms) { // cool fadeout effect!
        Redraw();
      }
    }

    Gui2View::Process();
  }

  void Gui2Button::SetColor(const Vector3 &color) {
    this->color = color;
    captionLook = -1; // Redraw picks the caption colour for the current look
    Redraw();
  }

  void Gui2Button::Redraw() {
    int x, y, w, h;
    windowManager->GetCoordinates(x_percent, y_percent, width_percent, height_percent, x, y, w, h);
    float x_ratio = w / width_percent; // 1% width
    float y_ratio = h / height_percent; // 1% width
    int x_margin = int(round(x_ratio * 0.5));
    int y_margin = int(round(y_ratio * 0.5));

    // Look: a dark glass bar with a bright edge on the left; the focused one fills with the
    // bright colour and its text goes dark. The fill fades back after the focus leaves.
    Gui2Style *style = windowManager->GetStyle();
    Vector3 dark = style->GetColor(e_DecorationType_Dark1);
    Vector3 bright = style->GetColor(e_DecorationType_Bright2);
    if (toggleable && toggled) bright = style->GetColor(e_DecorationType_Toggled);

    bool focussed = IsFocussed();
    float fill = focussed ? 1.0f : clamp(1.0f - fadeOut_ms / (float)fadeOutTime_ms, 0.0f, 1.0f);
    Vector3 body = dark * (1.0f - fill) + bright * fill;
    int alpha = int(round(165 + 75 * fill));
    if (!active) body = style->GetColor(e_DecorationType_Dark2);
    Vector3 edge = focussed ? color : bright;
    if (!active) edge = style->GetColor(e_DecorationType_Dark2);

    int edgeWidth = std::max(3, int(round(x_ratio * 0.55)));
    image->DrawRectangle(0, 0, w, h, body, alpha);
    image->DrawRectangle(0, 0, edgeWidth, h, edge, 255);

    // the caption is a rendered texture: change it only when the look flips
    int look = !active ? 2 : (focussed ? 1 : 0);
    if (look != captionLook) {
      captionLook = look;
      if (look == 1) {
        captionView->SetOutlineColor(bright);
        captionView->SetColor(dark);
      } else {
        captionView->SetOutlineColor(dark);
        captionView->SetColor(look == 2 ? style->GetColor(e_DecorationType_Dark2) * 2.2f : color);
      }
    }

    image->OnChange();
  }

  void Gui2Button::ProcessWindowingEvent(WindowingEvent *event) {
    if (event->IsActivate() && active) {
      if (toggleable) {
        if (toggled) { toggled = false; } else { toggled = true; }
        Redraw();
      }
      sig_OnClick(this);
    } else {
      event->Ignore();
    }
  }

  void Gui2Button::OnGainFocus() {
    Redraw();
    sig_OnGainFocus(this);
  }

  void Gui2Button::OnLoseFocus() {
    fadeOut_ms = 0;
    sig_OnLoseFocus(this);
  }

}
