> **MISE À JOUR 2026-09-09 (Claude/ECABridge)** : cause racine trouvée, différente de
> l'hypothèse B ci-dessous. `Def->ComboChain` n'est PAS vide (vérifié par `dump_asset` — 4
> attaques valides). La vraie cause : `DT_Attacks` ne contenait **aucune ligne
> `BurnPanthera_*`**, donc ses attaques retombaient sur un fallback « legacy » plus lent que
> les lignes serrées de Meyo/Panthère (5-8 frames de startup) — elle se faisait donc
> systématiquement interrompre avant sa fenêtre active par n'importe quel adversaire piloté
> par la table. Fix appliqué : 4 lignes `BurnPanthera_G1..G4` ajoutées à `DT_Attacks`, plus un
> correctif du driver `-AutoDuel` (tirait à l'aveugle sur un minuteur fixe de 5 s sans vérifier
> l'état). Détails complets : `ProjectDocs/CLAUDE_GAMEPLAY_UPGRADE.md`. **Reste à faire** :
> confirmer par le run `-AutoDuel` headless décrit plus bas (non relancé cette session, RAM
> libre insuffisante) ; étendre le même fix à `PowerCombo`/`FatalCombo`.

# Ce qui bloque — dossier pour Lovable

Projet **Alkebulan War Game**, Unreal Engine 5.7, C++ (pas de Blueprint de
gameplay). Jeu de combat 3D en arène, style Naruto Shippuden Ultimate Ninja
Storm 4. Trois combattantes et combattants humains : **BurnPanthera**
(femme, feu/lave), **Meyo** (femme, eau), **Panthère Nébuleuse** (homme,
vent/vitesse).

---

## LE BLOCAGE, EN UNE PHRASE

**BurnPanthera n'attaque jamais.** Sur une partie complète, la fenêtre de
frappe de ses attaques n'est atteinte **aucune fois**, alors que son
adversaire l'atteint 37 fois.

Conséquence en cascade, et c'est ce que voit le joueur :

- **aucun effet de feu ni de lave** — le code qui les joue est dans la
  branche « le coup a porté », donc jamais exécuté pour elle ;
- **des mouvements qui paraissent inertes** — elle encaisse sans rendre ;
- l'impression que le pack Niagara ne fonctionne pas, alors qu'il n'est
  peut-être même pas en cause.

Pendant des jours le problème a été cherché du côté des effets. Il n'y est
probablement pas.

---

## LA MESURE QUI L'ÉTABLIT

Une trace a été posée dans `AWGFighterCharacter::UpdateAttack`, à l'endroit
exact où l'on teste si un coup porte. Elle imprime, à chaque image de la
fenêtre de frappe, la distance, l'orientation et la proximité du membre.

Partie automatique de 130 s, BurnPanthera contre Meyo :

```
total de traces « PORTEE » ............ 37
  dont Character_0 (BurnPanthera) ....  0     <-- LE PROBLEME
  dont Character_1 (Meyo) ............ 37
      contact ........................ 21
      TROP LOIN ...................... 16
      PAS DE CONTACT ................. 16

IMPACT element=1 (eau, Meyo) ......... 21
IMPACT element=3 (lave, BurnPanthera)   0
```

Zéro trace pour BurnPanthera ne veut pas dire « elle rate ». Cela veut dire
que **le code n'est jamais atteint** : elle n'entre pas dans la fenêtre de
frappe. Soit elle ne déclenche aucune attaque, soit son attaque n'a pas de
données de frappe valides.

L'élément est correct par ailleurs — le journal donne
`FX[AWGFighterCharacter_0] element=3`, soit Lava.

---

## CE QUI A DÉJÀ ÉTÉ ÉLIMINÉ

Ne pas re-proposer ces pistes, elles sont écartées par mesure :

| Hypothèse | Comment elle a été écartée |
|---|---|
| Mauvais élément sur la fiche | Journal : `element=3` (Lava). Correct. |
| Effets de vent qui fuiraient sur elle | Les deux spawns de vent sont gardés par `FX.Element == EAWGElement::Wind`. Inatteignables pour elle. |
| Interrupteur de diagnostic qui coupe les effets | `awg.CoupeFX` vaut 0. |
| Systèmes Niagara absents | Les trois systèmes de lave se chargent (`NS_AWG_FL_AOE_Shockwave`, `NS_AWG_FL_Hit`, `NS_AWG_FL_Impact_Volcanic`). |
| Effet d'impact joué sur la victime au lieu de l'attaquant | Lu dans le code : `FX->OnHitLanded()` est appelé sur **l'attaquant**. |
| Squelette ou maillage cassés | 46 clips vérifiés à 0,0000 d'écart après passage au maillage à 90 os. |

---

## LES DEUX HYPOTHÈSES QUI RESTENT

**A. Elle ne déclenche aucune attaque.** En duel automatique, le mode de
jeu pilote `Fighter1` par une minuterie qui appelle `StartChain`.
Si `Fighter1` n'est pas elle, ou si `StartChain` sort tôt (chakra, état,
`bActionsEnabled`), aucune attaque ne part.

**B. Elle attaque mais ses données de frappe sont vides.** Les attaques
sont pilotées par la donnée : une `DataTable` `DT_Attacks` fournit les
fenêtres, et `Def->ComboChain` les portées. Si ses lignes manquent ou si sa
`ComboChain` est vide, `bHasActiveAttack` reste faux et la fenêtre de
frappe n'existe jamais.

**B est la plus probable**, parce que le journal montre déjà que **tous ses
maillages d'effets sont vides** :

```
FX[BurnPanthera] apparition: skel=- anim=- static=- | projectile: skel=- anim=-
FX[Meyo]         ...                                 | projectile: skel=VortexEau anim=VortexEau_Anim
```

Sa fiche est donc renseignée **beaucoup moins complètement** que celle de
Meyo. Il est vraisemblable que la même lacune touche sa chaîne de combos.

---

## CE QU'IL FAUT REDONNER SI L'ON NE PEUT PAS TRAVAILLER SUR LA MACHINE

Le projet est **local uniquement** : `C:\Dev\Unreal Projects\Alkebulan_War_Game`.
Il n'y a **aucun dossier `Plugins`** à la racine. Aucun accès distant n'est
ouvert. Un intervenant qui ne peut pas exécuter Unreal ici doit donc rendre
du **texte que je peux appliquer moi-même**, et rien qui suppose une
manipulation à la souris dans l'éditeur — l'utilisateur ne câble pas de
graphes.

Ce qui est utile, par ordre de valeur :

1. **Du code C++ complet**, fichier par fichier, avec le chemin exact sous
   `Source/Alkebulan_War_Game/`. Pas de fragment à recoller.

2. **Des scripts Python pour commandlet Unreal** (`-run=pythonscript`),
   qui lisent ou écrivent des assets. Contrainte : l'API 5.7 diffère
   souvent de la documentation. Pièges déjà rencontrés, à éviter :
   - `AnimSequence.notifies` est **protégée** → passer par
     `AnimationLibrary.get_animation_notify_events` ;
   - le nom est `add_ANIMATION_notify_state_event`, pas `add_anim_...` ;
   - `get_assets_by_class` exige un `unreal.TopLevelAssetPath`, pas une
     chaîne ;
   - `get_socket_transform` sur un composant non enregistré rend
     **l'identité** (piège silencieux) ;
   - `RigHierarchy.get_initial_global_transform` n'existe pas ; c'est
     `get_global_transform(clé, initial=True)` ;
   - l'import FBX headless plante après coup sur Slate → poser
     `Interchange.FeatureFlags.Import.FBX 0` en tête de script.

3. **Des scripts Blender headless** (`blender --background --python`),
   version 4.0. Utilisés pour l'authoring d'animations et le rigging.

4. **Une méthode de diagnostic**, pas une conclusion. Ce projet a perdu
   beaucoup de temps sur des hypothèses raisonnables mais fausses ; ce qui
   fait avancer est une mesure qui distingue deux causes.

Ce qui n'est **pas** utile : toute réponse demandant d'ouvrir l'éditeur et
de cliquer, de câbler un Blueprint, ou d'utiliser Nanite / Lumen /
MegaLights / Virtual Shadow Maps.

---

## CONTRAINTES DURES DU PROJET

- **Matériel** : Intel Iris Xe, `atomic64 unsupported`, le moteur retombe en
  **D3D11 / SM5**. Nanite, Lumen, MegaLights et les Virtual Shadow Maps
  **ne s'exécutent jamais**. Ne rien proposer qui en dépende.
- **Exposition verrouillée à EV 12.** Tout matériau *masked* ou *opaque* de
  pack devient un carré noir. La correction éprouvée est de le remplacer par
  une variante **additive + unlit** construite avec sa propre texture.
- **L'utilisateur ne câble pas de graphes** (Blueprint, Animation Blueprint,
  Control Rig). Toute logique doit être écrite en C++ ou générée par script.
- **BurnPanthera n'a que feu, lave et magma.** Jamais d'eau, jamais de vent.
- Les trois personnages sont **humains** : pas de queue, pas d'attribut
  animal, malgré les noms félins.
- Variance de mesure de la machine : **±4 à 5 FPS de médiane** entre deux
  lancements identiques. Aucune conclusion de performance sur des
  lancements non contemporains.

---

## COMMENT REPRODUIRE LA MESURE

```
UnrealEditor.exe <projet>.uproject /Game/Maps/Arena_Beach ^
  -game -AutoDuel -windowed -ResX=1280 -ResY=720 -nosplash -nop4 -stdout ^
  -ini:Game:[/Script/Alkebulan_War_Game.AWGFightingGameMode]:Player1DefPath=/Game/Fighters/Defs/DA_Fighter_BurnPanthera.DA_Fighter_BurnPanthera
```

Puis compter dans le journal :

```
grep -c "PORTEE AWGFighterCharacter_0"   -> attendu > 0, mesuré 0
grep -oE "IMPACT element=[0-9]"          -> attendu du 3, mesuré uniquement 1
```

Options utiles : `-Shot` (captures en plein combat, écrites dans
`Saved/Captures/`), `-TestSol` (auto-test du terrain, 17 contrôles),
`-TestNoyade`, `-TestC`.

---

## FICHIERS À REGARDER EN PRIORITÉ

```
Source/Alkebulan_War_Game/AWGFighterCharacter.cpp   StartChain, UpdateAttack,
                                                    ApplyRowOverride
Source/Alkebulan_War_Game/AWGFighterDef.h           ComboChain, PowerChain,
                                                    FatalChain, FAWGElementFX
Source/Alkebulan_War_Game/AWGFightingGameMode.cpp   minuterie -AutoDuel
Content/Fighters/Defs/DA_Fighter_BurnPanthera       la fiche suspecte
Content/.../DT_Attacks                              les fenêtres de frappe
```

## LA QUESTION PRÉCISE À TRAITER

> Pourquoi `AWGFighterCharacter::UpdateAttack` n'atteint-il jamais sa
> fenêtre de frappe pour BurnPanthera, alors qu'il l'atteint 37 fois pour
> Meyo dans la même partie ? Est-ce que `StartChain` sort prématurément pour
> elle, ou est-ce que sa `ComboChain` / ses lignes de `DT_Attacks` sont
> vides ou mal nommées ?
