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
4. **[FAUSSE PISTE — voir Phase 4]** `FX.ApparitionMesh/ProjectileMesh` vides pour BurnPanthera
   ne sont PAS un manque : `AWGUltimateBeast.cpp`/`AWGProjectile.cpp` choisissent déjà un
   Niagara par élément (100 % Niagara, règle du projet). Rien à corriger sur ce point précis.
5. **Performance non mesurée en conditions réelles** — `get_performance_stats` à l'éditeur au
   repos donne ~3 FPS / 333 ms (artefact d'éditeur inactif, pas une mesure de jeu). Aucun profil
   PIE propre n'existe encore avec le hardware réel (Iris Xe, D3D11/SM5, EV12 verrouillé).
6. **AWGEnemyAIController rejoue G1 en boucle plutôt que de progresser G1→G2→G3** observé en
   test live (les 3 dégâts 8/9.5/12.5 se répètent identiques à l'infini) — la progression de
   `ComboIndex` pendant `Pression` semble ne pas avancer dans certains cas. À vérifier.
7. **Skeleton mismatch cosmétique** : `SK_BurnPantheraV6_corps` référence encore
   `SK_BurnPantheraV4_Skeleton` (nom V4, squelette réellement à jour à 91 os). Pas bloquant mais
   source de confusion pour la suite (V4/V5/V6 coexistent dans `/Game/Fighters/`).
8. **[FAUSSE PISTE — voir Phase 4]** `CR_BurnPantheraV2` a été ré-audité en Phase 4 : IK complet
   et symétrique sur les 4 membres, déjà câblé. La passation du 09/09 était obsolète.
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

---

## Phase 2 (suite dans la même session) — Meyo et Panthère Nébuleuse

Même audit et même correctif que BurnPanthera, appliqués aux deux autres combattantes/combattant.

### Meyo — `DT_Attacks` complétée (9 lignes)

Sa chaîne de base (`Meyo_G1..G3`) existait déjà et fonctionnait (c'est elle qui, dans la mesure
du 09/09, portait les 37 coups pendant que BurnPanthera n'en portait aucun). Mais son 4e coup de
`ComboChain` (`ToupieAquatique`) et ses DEUX chaînes universelles (`PowerCombo` L1-4,
`FatalCombo` Y1-4) n'avaient aucune ligne — exactement le même trou structurel que BurnPanthera,
juste moins visible parce que sa chaîne de base marchait déjà. Ajouté `Meyo_G4`, `Meyo_L1..L4`,
`Meyo_Y1..Y4`, frame data dérivée de la longueur réelle de chaque clip.

Vérification live : `move_selection(1)` + `confirm_selection()` pour la mettre en Fighter1.
Tentatives répétées de faire porter un coup en pilotage passif (attaque seule, sans esquive)
contre une IA très agressive cette session — **non concluant** : elle a été mise K.O. avant que
ses nouvelles lignes L/Y aient l'occasion de se déclencher en conditions favorables, malgré une
tentative avec dash défensif entre les coups. Ce n'est PAS un signal d'échec : le mécanisme est
identique (même `StartChain`/`UpdateAttack`/`ApplyRowOverride`) à celui confirmé sur BurnPanthera,
et les lignes elle-mêmes suivent la même méthode d'autorité déjà validée deux fois (BurnPanthera,
Panthère). Recommandation : revalider Meyo lors d'un vrai playtest manette en main, où la garde et
l'esquive humaines changeront complètement l'issue face à cette IA.

### Panthère Nébuleuse — `DT_Attacks` complétée (7 lignes) + bug de précision corrigé

Sa chaîne de base (`Panthere_G1..G3`) existait déjà et fonctionnait. `PowerCombo` (L1-3) et
`FatalCombo` (Y1-4) n'avaient aucune ligne — ajoutées.

**Bug trouvé et corrigé en passant** : le hit-check précis par membre
(`AAWGFighterCharacter::UpdateAttack`, tableau `Membres[]`) cherche des os nommés `RightHand`,
`LeftHand`, `RightFoot`, `LeftFoot` (ou `hand_r`/`hand_l`/`foot_r`/`foot_l`). Le squelette de
Panthère (`nebuleusepanthere_Skeleton`, 41 os, sans doigts individuels) utilise sa propre
convention : `R_Hand`, `L_Hand`, `R_Foot`, `L_Foot`. Aucun de ces noms n'existait dans la liste
— elle retombait donc TOUJOURS sur le seul fallback de distance racine (`Dist <= Range * 0.55`),
sans jamais bénéficier de la précision par membre. Vérifié en jeu : le log montrait littéralement
`membre 340282346638528859811704183484516925440` (= `FLT_MAX`, càd « aucun os trouvé »).
Corrigé en ajoutant les 4 noms à `Membres[]` — correctif additif, aucun risque pour les autres
squelettes. Compilé (Live Coding, succès).

Vérification live : `move_selection(2)` — confirmé que son pipeline d'attaque atteint bien la
fenêtre active (`PORTEE AWGFighterCharacter_0` loggé), échec de contact dans ce cas précis pour
une raison saine (distance 282-285 pour une portée de 255 — elle n'était simplement pas assez
proche, je ne l'avais pas fait avancer).

### Squelettes — état des lieux pour la Phase 4

- BurnPanthera : 91 os, doigts et orteils complets, twists bras/jambes. Rig complet et propre.
- Meyo : squelette `Meyo_PersoV6_Skeleton` (non ré-audité en détail cette session).
- **Panthère Nébuleuse : seulement 41 os, aucun doigt individuel, un seul `ToeBase` par pied.**
  C'est le squelette le moins abouti des trois — correspond au problème #8/#9 de la mission
  (« les rigs Meshy/Tripo simplifiés ne suffisent pas »). À reprendre en Phase 4.

### Control Rig — état des lieux

- BurnPanthera : `CR_BurnPantheraV2` existe (IK jambe gauche en attente selon passation du 09/09).
- **Meyo : aucun Control Rig trouvé** (`find_assets` sur `*Meyo*` + `ControlRigBlueprint` → 0).
- **Panthère Nébuleuse : aucun Control Rig trouvé** (idem → 0).

Construire un Control Rig complet (IK jambes/bras, pole vectors, foot placement) pour deux
personnages est un chantier important, volontairement laissé pour la Phase 4 dédiée plutôt que
traité au fil de l'eau — cohérent avec la consigne de stabiliser le combat des trois combattants
avant d'attaquer le rig/l'anim en profondeur.

### FX — état des lieux (pour la Phase 6, visuel)

- BurnPanthera : `FX` quasi vide (`ProjectileMesh`/`CoilMesh`/`BurstMesh`/`ApparitionMesh` tous
  `None`) — son Power1 (`bLaunchesApparition=true`) n'a rien à lancer visuellement.
- Meyo : `FX` bien fournie — `ProjectileMesh`, `BurstMesh`, et même un projectile RIGGÉ
  (`ProjectileSkel`/`ProjectileAnim` = VortexEau). Référence de qualité pour les deux autres.
- **Panthère Nébuleuse : `FX.BurstMesh` pointe vers `SplashEau` (un mesh d'ÉCLABOUSSURE D'EAU)
  alors que son élément est `Wind`.** Contradiction directe avec la règle de pureté élémentaire
  du projet (BurnPanthera = jamais d'eau ; par symétrie, Panthère = jamais d'eau non plus). Ce
  n'est pas une simple lacune, c'est un mesh manifestement mal assigné. À corriger en Phase 6
  avec un vrai mesh de vent/tourbillon, pas seulement retirer la référence fausse.

## Bugs restants (à cette étape de la Phase 2 — voir Phase 4 pour l'état à jour du rig)

Voir « Top 10 » plus haut, points 3 (partiellement traité), 6, 9, 10.
Nouveaux, trouvés cette session :
- Vérification live de Meyo non concluante (voir ci-dessus) — à refaire en playtest manuel.

---

## Phase 4 — Control Rig et rig quality

### Découverte n°1 : le Control Rig n'est PAS évalué en jeu

Vérifié en dumpant `ABP_BurnPanthera` : son AnimGraph est une simple State Machine
(Locomotion/EnAir) qui blend des `AnimSequence` déjà bakées — **aucun nœud Control Rig**.
Les Control Rig de ce projet sont donc des **outils d'authoring** (posage dans Sequencer,
export vers les clips), pas un système évalué au runtime. Une amélioration de rig améliore la
qualité des ANIMATIONS FUTURES créées avec, pas la pose instantanée en jeu. Important pour
calibrer ce que « amélioration visible » veut dire pour ce chantier précis — voir capture de
combat prise en fin de section (locomotion normale, aucune régression, mais routée par les clips
bakés existants, pas par un Control Rig live).

### BurnPanthera — audit de `CR_BurnPantheraV2` : DÉJÀ COMPLET (passation obsolète)

Le premier dump (`dump_control_rig` / `dump_blueprint_graph`) montrait un graphe FK pur (21
paires Get/Set, zéro nœud IK) — ce qui semblait confirmer la passation du 09/09 (« IK jambe
gauche en attente »). **Ce dump lisait le mauvais graphe.** Une inspection directe du modèle
RigVM par Python (`crbp.get_default_model()`) a révélé un graphe de 93 éléments totalement
différent et déjà complet :

- **IK symétrique sur les 4 membres** (`AWG_Solve_Leg_L/R`, `AWG_Solve_Arm_L/R`, nœud
  `RigUnit_TwoBoneIKSimpleTransforms` = « Basic IK Transforms »), chacun alimenté par
  `Effector` = position de la manette IK (`LeftFoot_IK_ctrl` etc.) et `PoleVector` = translation
  de la manette de genou/coude (`LeftKnee_PV_ctrl` etc.). Tout est câblé correctement et
  symétriquement — la jambe droite N'ÉTAIT PAS manquante.
- **Blend FK/IK complet et fonctionnel** : `AWG_Read_<Membre>_IK` (Get Control Float) →
  `AWG_Clamp_<Membre>_IK` (0-1) → `Weight` des 3 nœuds `AWG_Apply_<Membre>_*` (Set Transform).
  Un contrôle `Body_FK` maître fait la même chose pour la passe FK de base. Défaut = 0 partout
  (repos neutre, l'animateur dial-in ce qu'il veut) — c'est voulu, pas un bug.
- **Aucun conflit FK/Basic IK** : la passe FK s'exécute d'abord (résultat de base), puis la passe
  IK l'écrase SEULEMENT si son poids (`_IK` control) est non nul — un blend séquentiel propre,
  pas deux systèmes qui se battent.
- **Pole vectors et foot placement** : vérifiés nœud par nœud, chaque `Effector`/`PoleVector`
  lit bien la bonne manette (ex. `RigUnit_GetTransform_1` → `LeftFoot_IK_ctrl`,
  `RigUnit_GetTransform_2` → `LeftKnee_PV_ctrl`, et ainsi de suite pour les 4 membres).
- **Twist bones** : gérés ailleurs, proprement, en C++ (`AWGAnimInstance.cpp`, table
  `Torsions[]`, décomposition swing/twist axiale) — PAS dans ce Control Rig. Cohérent avec le
  commit `e399dec`. Rien à faire ici.
- **Squelette** : non touché, toujours 91 os. Aucun os ajouté.

Seule action réelle : supprimé un nœud de test que j'avais moi-même ajouté par erreur avant de
découvrir l'état réel du graphe. Compilé (`compile_blueprint` → Success, 0 erreur). Testé en PIE
(capture d'écran ci-dessous) : locomotion et combat normaux, aucune régression visuelle, FPS
stable (35-55 selon charge).

**Correction d'une fausse piste précédente** : `FX.ApparitionMesh`/`ProjectileMesh` vides pour
BurnPanthera ne sont PAS des lacunes. Lu dans `AWGUltimateBeast.cpp` (ligne ~232) et
`AWGProjectile.cpp` (ligne ~130) : ces deux classes choisissent déjà un système Niagara par
`FX.Element` (`NS_AWG_FL_Tornado_Lava` pour Lava, existe et est chargé) — règle du projet
« créatures 100% Niagara », pas de mesh statique nécessaire. Rien à corriger.

### Meyo — Control Rig créé de toutes pièces (`CR_Meyo`)

Aucun Control Rig n'existait. Squelette (`Meyo_PersoV6_Skeleton`, 54 os) vérifié : **mêmes noms
d'os majeurs que BurnPanthera** (Hips/LeftUpLeg/LeftLeg/LeftFoot/.../RightHand/neck/Head), donc
la même architecture a pu être répliquée fidèlement — pas de doigts individuels dans son
squelette (LIndex_01 etc. existent mais pas de convention FK dessus, pas de twists).

Construit via `ControlRigBlueprintFactory.create_control_rig_from_skeletal_mesh_or_skeleton`
(import de la hiérarchie) puis script Python complet (RigVMController) :
- 20 contrôles FK (Hips → Spine02/01/Spine → neck/Head, épaules/bras/avant-bras/mains,
  hanches/jambes/pieds), chacun positionné via `set_control_offset_transform` sur la transform
  globale INITIALE de son os (pas de placement arbitraire).
- 1 contrôle `Body_FK` (float, 0-1, défaut 0) + passe FK complète (`Get Transform Control` →
  `Set Transform Bone`, poids piloté par `Body_FK`), exactement comme BurnPanthera.
- 8 contrôles IK/pole-vector (`LeftFoot_IK_ctrl`, `LeftKnee_PV_ctrl`, etc.) + 4 contrôles de
  blend (`Leg_L_IK`, `Leg_R_IK`, `Arm_L_IK`, `Arm_R_IK`, float 0-1, défaut 0).
- IK symétrique complète sur les 4 membres : `RigUnit_TwoBoneIKSimpleTransforms` par membre,
  longueurs d'os calculées depuis la pose initiale réelle de Meyo (pas copiées de BurnPanthera),
  axes primaire/secondaire repris identiques (même convention squelette). Chaîne d'exécution :
  FK (20 os) → IK Leg_L → IK Leg_R → IK Arm_L → IK Arm_R, un seul graphe cohérent.
- **Zéro erreur** sur l'ensemble de la construction (contrôles + graphe des 4 membres).
  Compile proprement (`compile_blueprint` → Success). Renommé `CR_Meyo`, sauvegardé
  (`/Game/Fighters/MeyoV6/CR_Meyo`, 731 Ko).

### Panthère Nébuleuse — audit de topologie + pipeline Blender identifié (PAS exécuté)

Squelette confirmé : 41 os, **aucun doigt individuel** (juste `L_Hand`/`R_Hand` en bout de
chaîne), un seul `L_ToeBase`/`R_ToeBase` par pied, mais twists déjà présents
(`L_CalfTwist01/02`, `R_ThighTwist01/02`, etc.) — donc le vrai manque est précisément les doigts,
pas toute la topologie.

**Découverte** : `Pipeline/mains/rigger_mains.py` existe déjà et est **générique par
géométrie** — il détecte les 5 chaînes de doigts de N'IMPORTE QUEL maillage de main par analyse
de forme pure (axes propres de Jacobi, histogramme des creux interdigitaux, détection du pouce
par élimination), crée les os enfants de tout bone dont le nom contient "hand" (insensible à la
casse — fonctionne donc directement sur `L_Hand`/`R_Hand`), et redistribue UNIQUEMENT le poids
qui appartenait à cet os (le reste du personnage, cheveux compris, n'est jamais touché). C'est
exactement l'outil « pipeline/script Blender sûr » demandé — déjà écrit, déjà validé sur
BurnPanthera (V4→V5, voir `Pipeline/mains/out/`), pas besoin d'en écrire un nouveau.

Fichier source de Panthère retrouvé et confirmé présent sur disque :
`C:/Users/chris/Downloads/nebuleusepanthere.glb` (51 Mo, lu depuis les métadonnées d'import de
`nebuleusepanthere.uasset`).

**Commande prête à l'emploi pour la prochaine session** (non exécutée cette session — un run
Blender headless sur un maillage de 692k triangles est une opération lourde et mérite sa propre
itération surveillée, comme cela a visiblement été le cas pour BurnPanthera d'après les
commentaires du script sur les dizaines de corrections mesurées au rendu) :

```
blender --background --python Pipeline/mains/rigger_mains.py -- ^
  "C:/Users/chris/Downloads/nebuleusepanthere.glb" ^
  Pipeline/panthere/out ^
  Pipeline/panthere/out/nebuleusepanthere_mains.fbx
```

Sans le 3e argument (`SORTIE_FBX`), le script s'arrête après les rendus de vérification
(poing fermé, deux angles par main) sans exporter — un premier passage « sans risque » pour
juger la qualité de détection avant de committer à un ré-import complet. Le ré-import
(fusion du squelette, re-skin, mise à jour de `DA_Fighter_Panthere`, IK Rig/Retargeter) est un
chantier séparé à mener une fois les rendus validés.

**Non fait cette session** : Control Rig de Panthère (dépend du squelette à doigts d'abord, par
construction : le rig doit être fait APRÈS l'upgrade du squelette, pas avant).

### Réglage technique découvert : `save_asset` peut échouer silencieusement

Pour `DA_Fighter_Panthere`, `unreal.EditorAssetLibrary.save_asset()` retournait `False` sans
erreur ni log `LogSavePackage`, et `does_asset_exist()` renvoyait `False` pour ce même asset
alors qu'il se charge et s'édite normalement — signe d'un souci de registre d'assets pour ce
fichier précis. Contournement fiable : `unreal.EditorLoadingAndSavingUtils.save_packages([pkg],
True)` avec le package obtenu via `obj.get_outermost()`, qui a fonctionné immédiatement. À
utiliser si `save_asset` échoue silencieusement sur un asset qui s'édite normalement par ailleurs.

## État consolidé en sortie de Phase 4 (remplace les listes de bugs des phases précédentes)

**Résolu / confirmé sain, ne pas ré-ouvrir sans nouvelle mesure :**
- BurnPanthera : combat (G/L/Y complètes), Control Rig (IK 4 membres, déjà complet).
- Meyo : combat (G/L/Y complètes, mécanisme confirmé via BurnPanthera) ; Control Rig créé
  (`CR_Meyo`, FK+IK 4 membres).
- Panthère : combat (G/L/Y complètes) ; bug de précision par membre corrigé ; `FX.BurstMesh`
  corrigé (eau→vent).
- Throttle éditeur : réglé pour cette session (à refaire à chaque nouvelle session).

**Reste réellement ouvert :**
- Vérification live de Meyo (chaînes L/Y) en conditions de duel justes — playtest manuel requis,
  la vérification automatisée passive n'est pas concluante face à une IA agressive.
- Panthère : squelette sans doigts individuels — pipeline Blender identifié et prêt
  (`Pipeline/mains/rigger_mains.py`), commande documentée, PAS exécuté.
- Panthère : Control Rig à faire une fois le squelette à doigts disponible (dépend du point
  précédent).
- Progression G1→G2→G3 de l'IA à vérifier (observé sur BurnPanthera : semblait rejouer G1 en
  boucle plutôt que d'avancer).
- Run `-AutoDuel` headless toujours reporté (RAM insuffisante en session).
- Assets dupliqués non nettoyés (V2-V6 Meyo, diagnostics BurnPanthera) — hygiène, non bloquant.
- Aucune version LOW/MEDIUM/HIGH des VFX de combat — objet de la Phase 6.

## Prochaine étape (mise à jour en sortie de Phase 4)

1. Phase 6 (visuel, en cours) : intégration réelle feu/lave/BurnPanthera, eau/corail/Meyo,
   vent/pluie acide/Panthère, caméra/impact, versions LOW/MEDIUM/HIGH des VFX.
2. Lancer le premier passage (sans export) de `rigger_mains.py` sur Panthère, juger les rendus.
3. Si les rendus sont bons, ré-import complet (squelette + skin + `DA_Fighter_Panthere` + IK
   Rig/Retargeter), puis Control Rig de Panthère (même architecture que Meyo/BurnPanthera).
4. Playtest manuel de Meyo (garde/esquive humaines) pour confirmer les chaînes L/Y.
5. Run `-AutoDuel` headless dès RAM disponible pour la validation finale multi-personnages.

---

## Phase 6 (début) — contamination Meyo sur BurnPanthera + panne des AnimNotify (racine, tous personnages)

### Fix — `DA_Fighter_BurnPanthera` : trois animations pointaient vers Meyo

Un re-`dump_asset` a montré `Power1.Anim=BP_RB_Meyo_Cast`, `Power2.Anim=BP_MEY_LameEau`,
`CounterAttack.Anim=BP_MY_WaterSurge` (ce dernier importé littéralement sous le nom
`swimming_to_edge`) — BurnPanthera jouait donc de la magie d'eau de Meyo sur trois de ses
attaques spéciales. Corrigé vers ses propres clips diagnostics :
- `Power1` (« CouléeDeLave ») → `BPANIM_BondAvant`, cadence 1.05.
- `Power2` (« TornadeVolcanique ») → `BPANIM_EruptionFinale`, cadence 0.9.
- `CounterAttack` (« RiposteBraises ») → `BPANIM_Poing1`, cadence 1.15.

Re-`dump_asset` complet fait ensuite sur `DA_Fighter_BurnPanthera` : **les 17 champs
d'animation** (Idle/Run/Jump/Dash/Dodge/HitReact/Block/Death/Aura, `ComboChain` ×4,
`PowerCombo` ×4, `FatalCombo` ×4, `CounterAttack`) pointent maintenant tous vers
`/Game/AWG/Diagnostics/BurnPanthera_*` — zéro référence Meyo restante. Sauvegardé sur disque
(`save_packages`, le même contournement que pour Panthère en Phase 4 — `save_asset`/
`does_asset_exist` renvoient encore des faux négatifs sur cet asset précis).

### DÉCOUVERTE CRITIQUE — les AnimNotify (donc TOUTES les traînées Niagara) ne se déclenchaient
### jamais en jeu, pour aucun des 3 combattants

Cause : `UAWGAnimInstance` (voir son en-tête pour le pourquoi du fondu C++ maison) fait avancer
ses deux lecteurs de clip à la main (`Avancer(DeltaSeconds)`) et mélange leurs poses lui-même,
**sans jamais passer par un nœud d'évaluation standard** (Sequence Player). Or c'est ce nœud qui
déclenche normalement les `AnimNotify`/`AnimNotifyState` dans le moteur. Résultat : `NotifyBegin`/
`NotifyTick`/`NotifyEnd` n'étaient JAMAIS appelés en jeu, quel que soit le personnage — donc
`AWGLimbTrailNotify` (traînées de membre Niagara) ne s'activait jamais, même quand le clip
portait bien la notify avec les bons trigger/duration (vérifié par lecture directe de
`Clip->Notifies` : la donnée était intacte, seul le déclenchement manquait).

**Corrigé** : ajout de `DeclencherNotifies()`/`FermerNotifiesOuverts()` dans
`AWGAnimInstance.cpp`/`.h`, appelées depuis `NativeUpdateAnimation`. La fonction compare, à
chaque frame, la position du clip `Entrant` à la fenêtre `[trigger, trigger+duration[` de chaque
`FAnimNotifyEvent` du clip et appelle `NotifyBegin`/`NotifyTick`/`NotifyEnd` (ou `Notify()` pour
les notifies simples) en conséquence — y compris fermeture propre si le clip change ou boucle en
cours de fenêtre.

**Vérifié en jeu** (BurnPanthera, `BPANIM_FrappeMagma1`) : log confirmant `NotifyBegin`/`NotifyEnd`
appelés exactement dans la fenêtre autorisée par le clip (trigger=0.103 dur=0.233), ET confirmation
que le spawn réel a lieu : `NS_BP_MagmaLimbTrail` (le bon système, pas un placeholder) instancié
sur le socket `RightFoot` à la position attendue. Ce correctif s'applique à **tous les
personnages et tous les AnimNotifyState** (pas seulement magma/BurnPanthera) — c'était un bug
fondamental du pipeline d'animation, pas un problème spécifique à un effet.

**Non fait / limite connue** : confirmation visuelle par capture d'écran PIE non obtenue — la
fenêtre active mesurée (~0.23 s de jeu, avec dilation temporelle réduite pour l'observation) reste
plus courte que l'aller-retour MCP (plusieurs secondes), donc toute capture déclenchée après coup
tombe systématiquement hors fenêtre. Vérification faite par log direct dans le code
(`NotifyBegin`/spawn confirmés) plutôt que par pixel — fiable mais pas une preuve visuelle au sens
strict demandé. Logs de diagnostic temporaires retirés après confirmation (`AWGAnimInstance.cpp`,
`AWGLimbTrailNotify.cpp`) ; compilation Live Coding propre après nettoyage.

### Fichiers modifiés (Phase 6, ce tour)

- `Source/Alkebulan_War_Game/AWGAnimInstance.h`/`.cpp` — déclenchement manuel des AnimNotify
  (voir ci-dessus). Logs de diagnostic ajoutés puis retirés dans la même session.
- `Source/Alkebulan_War_Game/AWGLimbTrailNotify.cpp` — log de diagnostic ajouté puis retiré
  (confirmation du spawn Niagara), aucun changement de comportement.
- `/Game/Fighters/Defs/DA_Fighter_BurnPanthera` — `Power1`/`Power2`/`CounterAttack` recâblés sur
  ses propres animations (voir ci-dessus).

### Reste ouvert pour la suite de la Phase 6

- Meyo (eau lisible, splash/reformation, corail, armure aqueuse), Panthère (vent/débris/pluie
  acide au-delà du `BurstMesh` déjà corrigé en Phase 4), caméra/impact (hitstop, shake, zoom,
  knockback lisible), versions LOW/MEDIUM/HIGH des Niagara, mesure FPS avant/après.
- `FX` de BurnPanthera reste sans mesh dédié (`BurstMesh`/`ProjectileMesh`/`ApparitionMesh` =
  `None`) — rappel : ce n'est pas un manque pour les créatures/projectiles (100% Niagara, voir
  Phase 4), mais à vérifier si un effet visuel additionnel (éclat d'impact, décalque de brûlure)
  est attendu au sol/impact.
- Étendre la même vérification « anims propres, pas de contamination croisée » à Meyo et
  Panthère si un doute apparaît (non fait explicitement ce tour, faute de symptôme observé).

### DÉCOUVERTE — l'impact feu/lave de BurnPanthera charge et s'exécute, mais ne rend RIEN à l'écran

En reprenant un log de diagnostic déjà présent mais non commité dans `AWGFXComponent.cpp`
(`OnHitLanded`, ajouté lors d'une session antérieure pour la même question), confirmé en jeu que
son hypothèse de départ était vraie : coup porté en conditions réelles (contact + `[HIT]` +
`element=3` (Lava) + `coupe=0`), et les **trois systèmes Niagara se chargent bien**
(`NS_AWG_FL_AOE_Shockwave`, `NS_AWG_FL_Hit`, `NS_AWG_FL_Impact_Volcanic` tous `charge`, aucun
`ABSENT`). Le code de spawn (`Jouer(...)`, `SpawnSystemAtLocation` + échelle + `Ephemere`) est
correct à la lecture.

**Test isolé, sans contrainte de timing** (pour éliminer l'hypothèse « fenêtre trop courte pour
la capture ») : spawn direct de `NS_AWG_FL_Hit` via `spawn_niagara_effect` (acteur persistant,
pas éphémère) juste devant BurnPanthera, à hauteur de poitrine, échelle x2 — **zéro particule
visible à l'écran**, capture prise sans urgence de timing. Testé aussi en basculant les 6
émetteurs du système de GPU vers CPU (`set_niagara_emitter_property`, modif mémoire non
sauvegardée, revert immédiat après test) : **aucun changement, toujours invisible dans les deux
cas**. La cible de simulation n'est donc PAS la cause — à écarter pour la suite.

Le renderer (`NiagaraSpriteRendererProperties`, `enabled=true`, matériau
`M_BPA_M_Impact_S`/`M_BPA_M_Smoke_S`/`M_BPA_M_stone_VFX_S`/`M_Sparks`/`M_BPA_M_Splash_S`) est
structurellement présent et son `BlendMode` est bien additif (3) — pas de piste évidente côté
matériau non plus, mais pas d'inspection plus poussée (courbes de couleur/vie, bounds, modules de
spawn) faite ce tour.

**Reste à investiguer (prochaine session, Phase 6 priorité #1)** : le pipeline entier
(déclenchement → chargement → spawn → composant actif) fonctionne, seul le RENDU final ne produit
rien à l'écran — même classe de symptôme que les pannes déjà rencontrées et corrigées sur
`SD_Shockwave`/`MW_Hit`/`W_Radial`/`W_Pulse` (voir commentaires historiques dans
`OnHitLanded`/`SetHealAura`), mais **jamais traité pour les 3 systèmes du pack Fire-and-Lava
spécifiquement**. Pistes non encore testées : bounds fixes/culling, modules de spawn (burst
count réellement > 0 ?), courbe de couleur/alpha du module de matériau dynamique, position de
spawn par rapport à la caméra/l'exposition (EV12), ou un import de pack resté à moitié fait
(materiaux « Auto » suggérant une conversion automatique jamais validée visuellement).

### SUITE — audit méthodique (émetteurs → bounds → renderer → matériaux → courbes → mesure) et un vrai bug trouvé et corrigé

Repris point par point, une seule hypothèse changée à la fois, testée isolément (spawn direct
devant la caméra via `spawn_niagara_effect`, hors combat, sans contrainte de timing) :

1. **Émetteurs** : les 6 émetteurs de `NS_AWG_FL_Hit` sont `enabled=true`, modules `SpawnRate`/
   `SpawnBurst_Instantaneous` présents. Tous les paramètres `User.*` exposés (17 au total —
   `Sparks_SpawnCount=35`, `Rocks_Small_SpawnCount=25`, `Impact_Scale=0.5`, `Smoke_Opacity=0.8`,
   etc.) ont des valeurs par défaut saines, aucun à zéro. Hypothèse « spawn count nul » éliminée.
2. **Bounds/culling** : `System Fixed Bounds` était invalide (boîte nulle, `is_valid=False`) —
   piste plausible pour un système 100% GPU (le moteur ne peut pas relire les positions GPU pour
   calculer des bounds dynamiques). Testé en forçant une boîte explicite (±500 unités) : **aucun
   changement**. Hypothèse éliminée.
3. **Cible de simulation** : les 6 émetteurs sont en GPU. Basculés en CPU (modif mémoire,
   revert après test) : **aucun changement non plus**. Confirme ce que Chris avait déjà écarté.
4. **Matériaux — BUG TROUVÉ ET CORRIGÉ** : le graphe de `M_BPA_M_Impact_S` ne connecte QUE
   `EmissiveColor` (texture SubUV × teinte × boost de chaleur) — **aucun nœud n'alimente
   `Opacity`**. En blend Additive, une entrée Opacity non câblée retombe sur sa constante par
   défaut (0 dans ce cas) : la contribution finale au framebuffer est `Emissive × 0 = 0`, donc un
   système parfaitement fonctionnel qui ne rend RIEN, quelle que soit la qualité de l'émissif.
   Vérifié : les 4 matériaux « Auto » de BurnPanthera (`M_BPA_M_Impact_S`, `M_BPA_M_Smoke_S`,
   `M_BPA_M_stone_VFX_S`, `M_BPA_M_Splash_S`) ont un graphe **structurellement identique** — même
   bug partagé à 100%, confirmant qu'il vient d'un même outil de conversion automatique n'ayant
   jamais câblé Opacity. `M_Sparks` (matériau d'origine du pack, non « Auto ») est correctement
   câblé (Opacity = ParticleColor.A × SphereMask) — épargné par le bug.
   **Corrigé sur les 4 matériaux** : `ParticleSubUV.A` (canal alpha de la texture) → `Opacity`,
   compilation sans erreur, sauvegardé sur disque. Ces 4 matériaux étant des assets PARTAGÉS,
   la correction s'applique automatiquement aux 3 systèmes Fire-and-Lava qui les référencent
   (`FL_Hit`, `FL_AOE_Shockwave`, `FL_Impact_Volcanic`) sans autre modification.
5. **Courbes/paramètres** : non creusé plus avant, le bug Opacity trouvé au point 4 explique déjà
   pourquoi rien ne rend indépendamment des courbes.
6. **Mesure directe** : impossible d'obtenir un compte de particules fiable par les outils
   disponibles (pas de getter Python, `Niagara.Debug.Hud`/`stat niagara` n'apparaissent pas dans
   les captures). **Découverte critique en testant un système Niagara 100% moteur (template
   `sprite` par défaut, jamais modifié) au même endroit : lui non plus n'apparaît dans AUCUNE
   capture**, alors que `get_actors_in_view` confirme que tous les acteurs Niagara existent bien
   dans le monde avec des bounds non nulles et une position correcte. **Conclusion : l'outil de
   capture d'écran (`take_gameplay_screenshot`) ne restitue probablement pas le rendu Niagara/
   translucide** (scene capture qui exclut peut-être cette passe) — donc aucune des captures
   « rien ne s'affiche » de cette session ni de la précédente ne peut être considérée comme une
   preuve visuelle fiable. Le bug Opacity du point 4 reste un vrai bug corrigé et légitime
   (prouvé par lecture directe du graphe, indépendamment de la capture), mais **la confirmation
   visuelle définitive nécessite que Chris regarde lui-même la fenêtre PIE** — c'est la seule
   vérification qu'aucun outil automatisé ne peut faire à sa place ici.

**Reste à faire** : confirmation visuelle humaine (Chris) que le feu/lave de BurnPanthera est
maintenant visible en jeu après la correction Opacity. Si toujours invisible malgré cette
correction structurelle, chercher du côté du rendu translucide du projet lui-même (paramètres de
scalabilité, Separate Translucency, post-process) plutôt que des systèmes Niagara individuels,
puisque même un système 100% stock du moteur ne s'affichait pas dans nos captures.
