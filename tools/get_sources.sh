#!/bin/zsh
# Download the headers that the painting library is compiled against. Krita itself is not built.
# usage: tools/get_sources.sh <folder>        needs about 1.3 GB; what is there already is kept
set -e
mkdir -p "$1"; cd "$1"

repo() {    # name, address, tag, commit, then the folders that are needed (none: everything)
  local name=$1 url=$2 tag=$3 commit=$4; shift 4
  if [[ ! -d $name/.git ]]; then
    echo "getting $name $tag"
    if (( $# )); then
      git -c advice.detachedHead=false clone -q --depth 1 --branch $tag --filter=blob:none --sparse $url $name.part
      git -C $name.part sparse-checkout set "$@"
    else
      git -c advice.detachedHead=false clone -q --depth 1 --branch $tag $url $name.part
    fi
    mv $name.part $name
  fi
  [[ $(git -C $name rev-parse HEAD) == $commit ]] || { echo "$name is not at $tag"; exit 1; }
}

archive() { # folder, address, checksum
  [[ -d $1 ]] && return
  echo "getting $1"
  curl -fsSL -o $1.tar.gz $2
  [[ $(shasum -a 256 $1.tar.gz | cut -d' ' -f1) == $3 ]] || { echo "$1.tar.gz has a wrong checksum"; exit 1; }
  mkdir $1.part; tar -xzf $1.tar.gz -C $1.part --strip-components 1; mv $1.part $1
}

repo krita   https://invent.kde.org/graphics/krita.git     v6.0.5   1706bc8e0469b330017001fe9ddf89ddbfe15950 interfaces libs plugins/extensions/pykrita plugins/paintops
repo ki18n   https://invent.kde.org/frameworks/ki18n.git   v5.101.0 d21057fc1344f1714ea7970b380594fa04a8b7eb
repo kconfig https://invent.kde.org/frameworks/kconfig.git v5.101.0 7a1c0087aa174a7668bee7021a90331f339177ff
repo zug     https://github.com/arximboldi/zug.git         v0.1.1   4e8617e6baf7d277b54354abade5703363140792
repo lager   https://github.com/arximboldi/lager.git       v0.1.1   32310f899bd30741b97366dc442bbde2eb8ee7ce
archive eigen-3.4.0  https://gitlab.com/libeigen/eigen/-/archive/3.4.0/eigen-3.4.0.tar.gz 8586084f71f9bde545ee7fa6d00288b264a2b7ac3607b974e54d13e7162c1c72
archive boost_1_80_0 https://archives.boost.io/release/1.80.0/source/boost_1_80_0.tar.gz 4b2136f98bdd1f5857f1c3dea9ac2018effe65286cf251534b6ae20cc45e1847
echo "all sources are in $PWD"
