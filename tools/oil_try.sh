#!/bin/zsh
# builds oil_try next to the library. usage: oil_try.sh <out binary>
R=${0:A:h:h}; F=/Applications/krita.app/Contents/Frameworks
clang++ -std=c++17 -O3 -DQT_NO_KEYWORDS -F$F -I$R/plugin/lib -I$F/QtCore.framework/Headers -I$F/QtGui.framework/Headers $R/tools/oil_try.cpp $R/plugin/lib/oil.cpp $R/plugin/lib/wet_paint.cpp $F/QtCore.framework/QtCore $F/QtGui.framework/QtGui -Wl,-rpath,$F -o $1
