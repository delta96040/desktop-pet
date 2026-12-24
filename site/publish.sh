#!/bin/zsh
# Puts site/public online at https://delta96040.github.io/anypets/ from its own small repository.
set -euo pipefail
here=${0:A:h}; web="$here/../build/website"
[[ -f "$here/public/assets/pets/tabby.webp" ]] || { echo "Run site/make_assets.py first"; exit 1; }
if grep -rqE "/Users/|@gmail" "$here/public"; then echo "Something private is in site/public"; exit 1; fi
if [[ ! -d "$web/.git" ]]; then
  mkdir -p "$web"; git -C "$web" init -qb main
  for k in user.name user.email; do git -C "$web" config $k "$(git -C "$here" config $k)"; done
  git -C "$web" remote add origin git@github.com:delta96040/anypets.git
fi
rsync -a --delete --exclude .git --exclude README.md --exclude .DS_Store "$here/public/" "$web/"
print "# AnyPets' website\n\nhttps://delta96040.github.io/anypets/\n\nThe app and this page's source are at https://github.com/delta96040/desktop-pet" > "$web/README.md"
git -C "$web" add -A
git -C "$web" diff --cached --quiet || git -C "$web" commit -qm "${1:-Update the site}"
git -C "$web" push -u origin main
