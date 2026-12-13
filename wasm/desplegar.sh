#!/usr/bin/env bash
# Publishes wasm/dist on the EC2 of jmd-learn.online: https://jmd-learn.online/hackathon-futbol/
# Usage: wasm/desplegar.sh      (build first with wasm/build.sh)
set -euo pipefail
LLAVE=${LLAVE:-$HOME/Downloads/curdilmer.pem}
H=ubuntu@3.151.56.55
cd "$(dirname "$0")"
test -f dist/index.html && test -f dist/gameplayfootball.wasm && test -f dist/gameplayfootball.data
scp -q -i "$LLAVE" hackathon-futbol.conf $H:/tmp/hackathon-futbol.conf
# streamed: no temporary archive on this Mac
COPYFILE_DISABLE=1 tar --no-xattrs -cf - -C dist . | ssh -i "$LLAVE" $H 'rm -rf /tmp/hf-nuevo && mkdir -p /tmp/hf-nuevo && tar -xf - -C /tmp/hf-nuevo'
ssh -i "$LLAVE" $H 'set -e
cd /tmp/hf-nuevo
# the data file is not in the list of the server precompressor: its .gz is made here
nice -n 19 gzip -6 -k -n gameplayfootball.data && touch -r gameplayfootball.data gameplayfootball.data.gz
sudo mkdir -p /var/www/hackathon-futbol
sudo rsync -a --delete /tmp/hf-nuevo/ /var/www/hackathon-futbol/ 2>/dev/null || { sudo rm -rf /var/www/hackathon-futbol.nuevo; sudo cp -a /tmp/hf-nuevo /var/www/hackathon-futbol.nuevo; sudo rm -rf /var/www/hackathon-futbol; sudo mv /var/www/hackathon-futbol.nuevo /var/www/hackathon-futbol; }
sudo chown -R root:root /var/www/hackathon-futbol && sudo chmod -R a+rX /var/www/hackathon-futbol
rm -rf /tmp/hf-nuevo
if ! sudo grep -q "snippets/hackathon-futbol.conf" /etc/nginx/sites-enabled/jmd-learn; then
  mkdir -p ~/backups-nginx; sudo cp /etc/nginx/sites-enabled/jmd-learn ~/backups-nginx/jmd-learn.antes-hackathon-futbol-$(date +%Y%m%d-%H%M)
  sudo cp /tmp/hackathon-futbol.conf /etc/nginx/snippets/hackathon-futbol.conf
  sudo sed -i "s#^    include /etc/nginx/snippets/oficina.conf;#&\n    include /etc/nginx/snippets/hackathon-futbol.conf;#" /etc/nginx/sites-enabled/jmd-learn
else
  sudo cp /tmp/hackathon-futbol.conf /etc/nginx/snippets/hackathon-futbol.conf
fi
sudo nginx -t 2>&1 | tail -1 && sudo systemctl reload nginx
ls -la /var/www/hackathon-futbol | awk "{print \$5, \$9}" | tail -8; df -h / | tail -1 | awk "{print \"servidor libre:\", \$4}"'
for f in "" gameplayfootball.js gameplayfootball.wasm gameplayfootball.data; do
  curl -s -o /dev/null -H "Accept-Encoding: gzip, br" -w "$f %{http_code} %{size_download} bytes %{content_type}\n" "https://jmd-learn.online/hackathon-futbol/$f"
done
curl -sI https://jmd-learn.online/hackathon-futbol/ | grep -i "cross-origin" || echo "FALTAN cabeceras COOP/COEP"
