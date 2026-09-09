# CLAUDE — Journal de mise à niveau gameplay/combat/anim/VFX

Session du 2026-09-09. Rôle : Lead Gameplay/Combat/Animation/VFX/Technical Art.
Accès confirmés en début de session : projet local, Git, web, ECABridge MCP (lecture ET écriture testées).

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
- Reste non confirmé formellement : un atterrissage de coup complet et reproductible en conditions
  de duel équitable (mon test manuel via Python n'a piloté BurnPanthera que passivement/en
  esquive isolée, sans jeu défensif complet, et un round de test a dérivé sur 11 minutes réelles
  à cause du pilotage manuel — pas représentatif d'un vrai `-AutoDuel`).

### Prochaine étape immédiate (avant toute nouvelle feature)
Relancer la mesure **sanctionnée par le projet** : le run headless documenté dans
`BLOCAGE_POUR_LOVABLE.md` (`-game -AutoDuel ... -ini:...Player1DefPath=...BurnPanthera`), avec le
driver corrigé (fix #1) et les lignes `DT_Attacks` ajoutées (fix #2), puis compter
`PORTEE AWGFighterCharacter_0` et `IMPACT element=3` dans le journal. Attendu : > 0 sur les deux,
là où c'était 0 avant. **Ne pas lancer ce test tant que la RAM libre est sous ~4-5 Go** (2,7 Go
libres mesurés cette session) — attendre que l'éditeur ou d'autres applications libèrent de la
mémoire, ou fermer l'éditeur proprement d'abord (avec l'accord de Chris, pas de destruction de
travail en cours).

---

## Fichiers modifiés

- `Source/Alkebulan_War_Game/AWGFightingGameMode.cpp` — driver `-AutoDuel` conditionné à l'état
  Neutral (voir Fix 1). Contient aussi des changements antérieurs non commités (capture d'écran
  via `FScreenshotRequest`, non touchés cette session).
- `Source/Alkebulan_War_Game/AWGFighterCharacter.cpp` — ajout d'un log `CLASH` permanent (léger,
  utile pour le suivi futur) dans `UpdateAttack`. Les traces de diagnostic temporaires
  (`STARTCHAIN`) ajoutées puis retirées dans la même session.
- `/Game/Data/DT_Attacks` (DataTable) — 4 lignes ajoutées : `BurnPanthera_G1/G2/G3/G4`.

## Assets modifiés

- `/Game/Data/DT_Attacks` : +4 lignes (additif seulement, rien retiré ni modifié sur les lignes
  Meyo/Panthère existantes).

## Tests effectués

- Compilation Live Coding x4 (toutes réussies, zéro erreur/warning C).
- PIE manuel via ECABridge/Python : confirmation de select→intro→fighting, confirmation de
  `StartChain`/`StartAttack`/`ApplyRowOverride` fonctionnels post-fix, élimination de l'hypothèse
  clash, élimination de l'hypothèse `ComboChain` vide (fausse piste du doc de blocage original).
- **Non fait** : run `-AutoDuel` headless complet post-fix (bloqué par RAM libre insuffisante
  pour lancer un second processus Unreal en toute sécurité — 2,7 Go libres sur 16 Go).

## FPS avant / après

Non mesuré en conditions de jeu réelles cette session (seule une mesure d'éditeur au repos a été
prise, non représentative — voir problème #5). Profiling PIE/headless à faire en Phase 10.

## Bugs restants

Voir « Top 10 » ci-dessus, points 3, 4, 6, 8, 9, 10 non traités cette session.

## Prochaine étape

1. Valider le fix BurnPanthera par le run `-AutoDuel` headless sanctionné (dès RAM disponible).
2. Étendre le fix `DT_Attacks` à `PowerCombo` (L1-L4) et `FatalCombo` (Y1-Y4) de BurnPanthera.
3. Vérifier la progression G1→G2→G3 de l'IA (problème #6).
4. Reprendre l'audit Control Rig (`CR_BurnPantheraV2`, IK jambe gauche en attente).
5. Auditer Meyo et Panthère Nébuleuse avec la même profondeur (Control Rig, ABP, VFX).
