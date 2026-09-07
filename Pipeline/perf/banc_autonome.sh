#!/usr/bin/env bash
# Banc de performance EN JEU AUTONOME — la mesure de reference.
#
# Pourquoi pas dans l'editeur : mesure en PIE, l'interface de l'editeur ajoute
# 4,8 ms de GPU et 28 ms de fil de jeu, et ses fenetres gonflaient le compte a
# 2 212 draw calls et 1,94 million de triangles. En jeu autonome la meme scene
# tombe a 101 draw calls et 38 847 triangles : c'est la seule mesure honnete.
#
# Piege : le drapeau -csv passe en ligne de commande fait planter le RHI sur
# cette machine (Assertion failed: GRHIGlobals.IsRHIInitialized). On lance donc
# la capture APRES le chargement, via -ExecCmds.
#
# Piege : Git Bash convertit /Game/... en C:/Program Files/Git/Game/... —
# d'ou MSYS_NO_PATHCONV=1.
#
# Usage :  Pipeline/perf/banc_autonome.sh <etiquette> [secondes]

set -u
ETIQ="${1:-sans_nom}"
DUREE="${2:-160}"
# Commandes console supplementaires : permet d'essayer un reglage SANS
# toucher au fichier de configuration, donc sans recompilation de shaders
# qui fausserait la premiere mesure. Exemple :
#   AWG_CMDS="r.ScreenPercentage 60" Pipeline/perf/banc_autonome.sh res60
SUP="${AWG_CMDS:-}"
RACINE="C:/Dev/Unreal Projects/Alkebulan_War_Game"
UE="/c/Program Files/Epic Games/UE_5.7/Engine/Binaries/Win64/UnrealEditor.exe"
SORTIE="$RACINE/Saved/Perf"
mkdir -p "$SORTIE"

rm -f "$RACINE/Saved/Profiling/CSV/"*.csv 2>/dev/null

MSYS_NO_PATHCONV=1 timeout "$DUREE" "$UE" \
  "$RACINE/Alkebulan_War_Game.uproject" "/Game/Maps/Arena_Beach" \
  -game -AutoDuel -windowed -ResX=1280 -ResY=720 \
  -nosplash -nop4 -stdout -csvGpuStats \
  -ExecCmds="${SUP:+$SUP, }CsvProfile Frames=1200" \
  > "$SORTIE/autonome_$ETIQ.log" 2>&1

CSV=$(ls -t "$RACINE/Saved/Profiling/CSV/"*.csv 2>/dev/null | head -1)
if [ -z "$CSV" ]; then
  echo "AUCUN CSV — le jeu n'a pas atteint la capture"
  exit 1
fi
cp "$CSV" "$SORTIE/autonome_$ETIQ.csv"
echo "CSV : $SORTIE/autonome_$ETIQ.csv"
python "$RACINE/Pipeline/perf/lire_csv.py" "$SORTIE/autonome_$ETIQ.csv" "$ETIQ"
