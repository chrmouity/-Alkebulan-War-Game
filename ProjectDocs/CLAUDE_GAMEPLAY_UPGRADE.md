# CLAUDE — Journal de mise à niveau gameplay/combat/anim/VFX

Session du 2026-09-09. Rôle : Lead Gameplay/Combat/Animation/VFX/Technical Art.
Accès confirmés en début de session : projet local, Git, web, ECABridge MCP (lecture ET écriture testées).

---

## DÉCOUVERTE CRITIQUE (Phase 2) — le PIE tournait à 3 FPS

`get_performance_stats` donnait ~3 FPS / 333 ms partout, y compris en plein combat, sur une
scène triviale (27 795 triangles, 7 draw calls). Cause : préférence éditeur
**`EditorPerformanceSettings.bThrottleCPUWhenNotForeground` = True** — l'éditeur bride
volontairement le thread principal (donc le tick du monde PIE) quand sa fenêtre n'a pas le focus,
ce qui est TOUJOURS le cas quand on pilote uniquement par ECABridge/MCP sans jamais cliquer dans
la fenêtre. Corrigé via Python (`s.set_editor_property("bThrottleCPUWhenNotForeground", False)`)
→ **passage a 42,5 FPS / 23,5 ms** immédiatement. C'est un réglage utilisateur (pas un asset
projet), donc rien à committer, mais **toute session future pilotée par ECABridge doit refaire ce
réglage en tout début de test PIE**, sinon les fenêtres de frappe courtes (4-6 frames) sont
sautées par un DeltaTime énorme et TOUT looks comme un bug de combat qui n'en est pas un — c'est
très probablement ce qui a fait échouer une partie de mes premiers tests de vérification cette
session avant que je ne le détecte.

---

## État initial (audit)

Le projet est **beaucoup plus avancé** que « prototype avec assets IA ». Système de combat C++
complet et déjà sophistiqué : chaînes G/L/Y, hitstop, clash, buffer d'entrée, cadrage de caméra
dynamique façon Storm, règle de noyade (Meyo peut traîner un adversaire non-aquatique dans le
lagon), IA de duel à lecture/décision/exécution avec postures (Approche/Engagement/Pression/
Souffle/Garde/Esquive/AntiAir/Contournement/Distance), rig BurnPanthera V6 à 91 os propre et
complet (doigts, orteils, twists bras/jambes). Beaucoup de sessions précédentes (fichiers de
passation dans `ProjectDocs/`) ont déjà posé des fondations solides.

Un blocage précis, documenté et non résolu bloquait toute validation ultérieure :
`ProjectDocs/BLOCAGE_POUR_LOVABLE.md` — **BurnPanthera n'atteint jamais sa fenêtre de frappe**
(0 coup porté sur 130 s de duel automatique contre 37 pour l'adversaire). Comme tout le reste
(VFX de lave, moveset, ressenti) dépend de cette fenêtre de frappe, ce blocage était la priorité
absolue avant toute autre amélioration.

---

## Top 10 problèmes identifiés

1. **[CORRIGÉ] `DT_Attacks` ne contient aucune ligne pour BurnPanthera** — cause racine réelle du
   blocage. Meyo et Panthère ont des frame data serrées (5-8 frames de startup) ; BurnPanthera
   retombait sur le fallback « legacy » plus lent, donc systématiquement interrompue avant sa
   fenêtre active par n'importe quel adversaire piloté par la table.
2. **[CORRIGÉ] Driver `-AutoDuel` naïf** — tirait `StartChain` sur un minuteur fixe de 5 s sans
   vérifier l'état du combattant ; une entrée tombée pendant un HitStun se bufferisait et
   expirait (fenêtre de 0,2 s) avant le retour à l'état neutre. Corrigé : le driver ne tire plus
   que si `GetFighterState() == Neutral`, à un rythme de 0,4 s.
3. **BurnPanthera n'a que 3 des 4 chaînes couvertes par la table** — PowerCombo (L1-L4) et
   FatalCombo (Y1-Y4) tournent encore en fallback legacy. Même correctif que #1 à appliquer.
4. **FX.ApparitionMesh / ProjectileMesh / CoilMesh / BurstMesh tous `None` pour BurnPanthera** —
   son Power1 (`bLaunchesApparition=true`) n'a pas de mesh d'apparition. Meyo a ses meshes
   riggés (dragon d'eau) ; BurnPanthera n'a pas l'équivalent lave/magma.
5. **Performance non mesurée en conditions réelles** — `get_performance_stats` à l'éditeur au
   repos donne ~3 FPS / 333 ms (artefact d'éditeur inactif, pas une mesure de jeu). Aucun profil
   PIE propre n'existe encore avec le hardware réel (Iris Xe, D3D11/SM5, EV12 verrouillé).
6. **AWGEnemyAIController rejoue G1 en boucle plutôt que de progresser G1→G2→G3** observé en
   test live (les 3 dégâts 8/9.5/12.5 se répètent identiques à l'infini) — la progression de
   `ComboIndex` pendant `Pression` semble ne pas avancer dans certains cas. À vérifier.
7. **Skeleton mismatch cosmétique** : `SK_BurnPantheraV6_corps` référence encore
   `SK_BurnPantheraV4_Skeleton` (nom V4, squelette réellement à jour à 91 os). Pas bloquant mais
   source de confusion pour la suite (V4/V5/V6 coexistent dans `/Game/Fighters/`).
8. **BurnPanthera n'a pas de Control Rig actif confirmé** (`CR_BurnPantheraV2` existe mais son
   branchement IK jambe gauche restait « en attente » selon `PASSATION` du 09/09) — non
   ré-audité cette session, prochaine étape Phase 4.
9. **Assets dupliqués / diagnostics non nettoyés** : dossiers `BurnPanthera_Kicks_20260907`,
   `BurnPanthera_V4_20260907`, `BurnPanthera_Reactions_20260907`, `MeyoV2` à `MeyoV6` coexistent.
   Fonctionnel mais alourdit le projet (Nanite/PCG hors de propos ici — juste de l'hygiène).
10. **Aucune version LOW/MEDIUM/HIGH des VFX de combat** (section 15 de la mission) — tous les
    Niagara AWG_FL_*/AWG_MW_*/AWG_W_* n'ont qu'une seule qualité.

---

## Ce qui a été fait cette session

### Fix 1 — Driver `-AutoDuel` (`AWGFightingGameMode.cpp`)
Le timer qui pilote Fighter1 en vérification automatique ne tire plus à l'aveugle toutes les
5 s ; il vérifie `Fighter1->GetFighterState() == Neutral` avant de tirer, à un rythme de 0,4 s.
Compilé et validé (Live Coding, aucune erreur).

### Fix 2 — `DT_Attacks` : 4 lignes ajoutées pour BurnPanthera
`BurnPanthera_G1` à `G4`, mappées sur `BPANIM_FrappeMagma1/2/3` et `BPANIM_EruptionFinale`,
avec des frame data compétitives (5-8 frames de startup, alignées sur Meyo/Panthère) au lieu du
fallback legacy plus lent. Dégâts/knockback/hitstun repris des valeurs `ComboChain` existantes
pour ne rien changer à l'équilibrage déjà décidé — seule la VITESSE D'EXÉCUTION change.

### Vérification live (PIE, sans headless — RAM libre trop faible pour un second process)
Confirmé via Python/ECABridge sur l'éditeur déjà ouvert :
- Avant le fix #2 : `StartChain` était bien appelée sur BurnPanthera (Fighter1), mais **une
  hypothèse du document de blocage était fausse** — son `ComboChain` n'est PAS vide (vérifié par
  `dump_asset` sur `DA_Fighter_BurnPanthera` : 4 attaques valides). La vraie cause était
  l'absence de lignes `DT_Attacks`, pas une fiche de personnage incomplète sur ce point précis.
- Après le fix #2 : `StartChain` → `ApplyRowOverride` retourne `rowApplied=1` et l'anim
  `BPANIM_FrappeMagma1` se lance correctement. Le pipeline d'attaque fonctionne.
- **Hypothèse clash testée et éliminée** : ajout d'un log dans la branche de clash
  (`OnClash`/`UpdateAttack`) — zéro occurrence sur toute la session de test. Les tentatives de
  BurnPanthera ne se résolvent pas non plus en clash silencieux.
### Phase 2 — chaînes L/Y complétées + vérification live réussie

Après avoir corrigé le throttle CPU (voir plus haut), refait le test en PIE avec le monde qui
tourne enfin a vitesse normale (42,5 FPS). Résultat, log a l'appui :

```
PORTEE AWGFighterCharacter_2 : dist 196 / portee 240 | face 0.99 | membre 111 -> contact
[HIT] Attacker=AWGFighterCharacter_2 Victim=AWGFighterCharacter_3 RawDamage=7.0 FinalDamage=1.1
      HealthBefore=100.0 HealthAfter=98.9 State=Block HitStun=0.30 Reaction=Light
```

**BurnPanthera porte des coups.** Le bug documenté dans `BLOCAGE_POUR_LOVABLE.md` est résolu et
confirmé EN JEU, pas seulement par lecture de code. Vérifié dans la foulée :
- **Garde** : dégât réduit 7.0 → 1.1 quand la victime bloque (cohérent avec le facteur x0.15 du
  code). Fonctionne.
- **Knockback** : position de l'adversaire mesurée entre trois coups successifs —
  déplacement net a chaque impact (ex. (-504,2) → (-94,82) → (-106,-338) pendant une série
  subie). Fonctionne.
- **HitStun / transitions d'état** : les logs `[HIT]` montrent `State=Neutral`, `State=Attack`,
  `State=HitStun` selon le moment exact de l'impact — les trois états s'enchaînent correctement.
- **Combo tracking** : `combo_hits` passe de 0 a 1 apres un premier coup porté.
- Étendu le même correctif (frame data `DT_Attacks`) aux deux chaînes universelles restantes de
  BurnPanthera : **`BurnPanthera_L1..L4`** (PowerCombo : BondAvant/Balayage/FrappeMagma2/
  EruptionFinale) et **`BurnPanthera_Y1..Y4`** (FatalCombo : Poing1/Poing2/Balayage/CoupDeGrace).
  Les 12 lignes (G+L+Y) couvrent maintenant l'intégralité de son moveset universel. Frame data
  dérivée de la longueur réelle de chaque clip (`SequenceLength`), alignée sur le rythme
  Meyo/Panthère (5-9 frames de startup selon le poids du coup).
- **Non isolé formellement** : les cancels (`CancelFrame` / fenêtre de combo) — observés
  indirectement via `combo_hits` qui progresse, mais pas testé coup par coup avec chronométrage.
  A vérifier plus finement si un doute apparaît en jeu.
- Note en passant : dans un des rounds de test, l'IA adverse a enchainé une série complète
  (Light/Medium/Heavy) sans que BurnPanthera — pilotée en pur attaquant, sans esquive ni garde de
  ma part — ne trouve d'ouverture. Ce n'est PAS un bug (le système a correctement logué "TROP
  LOIN" quand elle tentait de riposter hors de portée après avoir été repoussée) : c'est le
  comportement attendu d'un combattant qui ne se défend jamais face à une IA qui presse. A garder
  en tête pour le calibrage de la difficulté, pas pour une correction de code.

---

## Fichiers modifiés

- `Source/Alkebulan_War_Game/AWGFightingGameMode.cpp` — driver `-AutoDuel` conditionné à l'état
  Neutral (voir Fix 1). Contient aussi des changements antérieurs non commités (capture d'écran
  via `FScreenshotRequest`, non touchés cette session).
- `Source/Alkebulan_War_Game/AWGFighterCharacter.cpp` — ajout d'un log `CLASH` permanent (léger,
  utile pour le suivi futur) dans `UpdateAttack`. Les traces de diagnostic temporaires
  (`STARTCHAIN`) ajoutées puis retirées dans la même session.
- `/Game/Data/DT_Attacks` (DataTable) — 12 lignes ajoutées au total :
  `BurnPanthera_G1..G4`, `BurnPanthera_L1..L4`, `BurnPanthera_Y1..Y4`.

## Assets modifiés

- `/Game/Data/DT_Attacks` : +12 lignes (additif seulement, rien retiré ni modifié sur les lignes
  Meyo/Panthère existantes).

## Réglage éditeur (non versionné, à refaire chaque session de test)

- `EditorPerformanceSettings.bThrottleCPUWhenNotForeground` mis à `False` pour cette session.
  C'est une préférence utilisateur locale (pas un fichier projet), donc rien à committer, mais
  **capital de le refaire à chaque nouvelle session ECABridge** avant tout test PIE chronométré.

## Tests effectués

- Compilation Live Coding x4 (toutes réussies, zéro erreur/warning C).
- PIE manuel via ECABridge/Python : confirmation de select→intro→fighting,
  `StartChain`/`StartAttack`/`ApplyRowOverride` fonctionnels, élimination de l'hypothèse clash,
  élimination de l'hypothèse `ComboChain` vide (fausse piste du doc de blocage original).
- **Après correction du throttle** : coup porté et confirmé en jeu (contact + `[HIT]` +
  réduction de dégâts en garde + knockback mesuré + transitions d'état correctes).
- **Non fait** : run `-AutoDuel` headless (RAM insuffisante — reporté a une session avec plus de
  RAM libre, décision de Chris).

## FPS avant / après

- **Avant correctif throttle** : ~3 FPS / 333 ms (éditeur bridé car hors focus — pas une mesure
  de jeu réelle, un artefact de préférence éditeur).
- **Après correctif throttle** : ~42,5 FPS / 23,5 ms, même scène (27 795 triangles, 7 draw
  calls). Aucune optimisation de contenu nécessaire pour ce chiffre — c'était uniquement le
  throttle. Un vrai profil de contenu (Niagara, matériaux, foliage) reste à faire en Phase 10.

## Bugs restants

Voir « Top 10 » ci-dessus, points 3, 4, 6, 8, 9, 10 non traités cette session.

## Prochaine étape

1. Valider le fix BurnPanthera par le run `-AutoDuel` headless sanctionné (dès RAM disponible).
2. Étendre le fix `DT_Attacks` à `PowerCombo` (L1-L4) et `FatalCombo` (Y1-Y4) de BurnPanthera.
3. Vérifier la progression G1→G2→G3 de l'IA (problème #6).
4. Reprendre l'audit Control Rig (`CR_BurnPantheraV2`, IK jambe gauche en attente).
5. Auditer Meyo et Panthère Nébuleuse avec la même profondeur (Control Rig, ABP, VFX).
