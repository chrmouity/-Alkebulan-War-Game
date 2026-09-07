# MISSION PRINCIPALE — ALKEBULAN WAR GAME / UNREAL ENGINE 5.7

Tu travailles directement dans mon projet de jeu vidéo sous **Unreal Engine 5.7**.

Ta mission ne consiste PAS simplement à ajouter quelques effets Niagara.

Je veux que tu construises et intègres un véritable :

**CHARACTER COMBAT + ELEMENTAL VFX + CINEMATIC CAMERA FRAMEWORK**

pour trois combattants majeurs :

1. **BurnPanthera**
2. **Meyo**
3. **Panthère Nébuleuse**

Le jeu possède une direction artistique **anime / cel-shading / combat ninja 3D très spectaculaire**.

La référence de qualité, de lisibilité et de mise en scène est l'expérience de combat de **Naruto Shippuden: Ultimate Ninja Storm 4**.

D'autres références de principes de combat peuvent inclure :

* Tobirama Senju pour la vitesse et les techniques d'eau ;
* Mei Terumi pour certaines sensations de fluides puissants ;
* Yagura Karatachi pour certaines idées aquatiques/coralliennes ;
* Gaï Maito pour l'intensité du corps-à-corps ;
* certains principes de vitesse et de puissance des combats de Dragon Ball.

IMPORTANT :

Ne copie aucun asset, texture, animation, mesh, shader ou effet propriétaire.

Analyse et reproduis seulement les **principes professionnels** :

* lisibilité ;
* anticipation ;
* accélération ;
* impact ;
* hit-stop ;
* mouvement ;
* timing anime ;
* silhouettes ;
* puissance ;
* caméra ;
* transition entre gameplay et cinématique ;
* VFX synchronisés avec les coups ;
* réaction de l'adversaire ;
* destruction / interaction environnementale ;
* continuité du combat.

L'objectif est de construire l'identité propre d'**Alkebulan War Game**.

---

# 0. AVANT TOUTE MODIFICATION

Analyse d'abord le projet existant.

Inspecte :

* Character Blueprints ;
* C++ existant ;
* Skeletal Meshes ;
* Skeletons ;
* Physics Assets ;
* Animation Blueprints ;
* montages ;
* State Machines ;
* locomotion ;
* système de combo ;
* hit detection ;
* dégâts ;
* hit reactions ;
* knockback ;
* launch ;
* dash ;
* garde ;
* caméra ;
* Niagara existant ;
* Material Instances ;
* Gameplay Tags ;
* sockets ;
* collision channels.

Ne détruis rien.

Ne remplace pas le système de combat existant sans raison.

Sauvegarde ou crée des variantes avant toute modification importante.

Utilise de nouveaux dossiers et une convention de noms claire.

---

# 1. OBJECTIF DE COMBAT GLOBAL

Le combat actuel doit être amélioré.

Je veux que le joueur puisse réellement :

**VOIR → COMPRENDRE → RESSENTIR**

chaque action.

À tout instant, on doit comprendre :

* qui attaque ;
* avec quel membre ;
* quelle technique est utilisée ;
* où elle va ;
* quand elle touche ;
* comment elle touche ;
* quelle est sa puissance ;
* comment l'adversaire réagit ;
* comment le combo continue.

Les VFX ne doivent jamais transformer les combats en amas illisibles de particules.

---

# 2. PHILOSOPHIE COMBAT TYPE ANIME CINÉMATIQUE

Un combo doit avoir une construction similaire à :

ANTICIPATION
→ mouvement initial

ACCÉLÉRATION
→ déplacement / dash / attaque

CONTACT
→ image parfaitement lisible du coup

IMPACT
→ flash court + VFX + hit reaction

HIT-STOP
→ éventuellement quelques frames seulement selon puissance

FOLLOW THROUGH
→ trajectoire du corps

REACTION
→ knockback / stun / launch / projection

CHASE
→ poursuite éventuelle

NEXT HIT
→ nouveau mouvement

FINISHER
→ mise en scène plus cinématique

RECOVERY
→ retour contrôlé au gameplay.

---

# 3. SYSTÈME DE CAMÉRA DE COMBAT

Améliore également la caméra.

Je veux une caméra dynamique inspirée des grands jeux de combat anime 3D.

Construis un système capable de choisir intelligemment :

* plan latéral ;
* légère contre-plongée ;
* plan rapproché ;
* medium shot ;
* tracking ;
* travelling ;
* rotation contrôlée ;
* légère caméra derrière l'attaquant ;
* caméra suivant un projectile ;
* caméra orientée vers l'impact ;
* plan large pour une attaque massive.

Mais :

**NE COUPE PAS LES PERSONNAGES INUTILEMENT.**

Dans un échange physique important, je veux généralement pouvoir voir :

* les jambes ;
* les bras ;
* les trajectoires ;
* la distance ;
* l'adversaire ;
* la source de l'attaque.

Évite les gros plans permanents.

---

# 4. CAMERA DIRECTOR

Créer idéalement un système central :

`BP_CombatCameraDirector`

ou équivalent.

Il doit recevoir des informations comme :

`AttackType`

`AttackPower`

`Attacker`

`Target`

`ImpactLocation`

`ComboIndex`

`CinematicPriority`

`Projectile`

`UltimateState`

`AwakeningState`

Puis choisir une caméra appropriée.

---

# 5. CAMERA IMPACT SYSTEM

Pour les coups puissants, ajouter avec modération :

* léger shake ;
* micro zoom ;
* FOV punch ;
* hit-stop ;
* frame flash ;
* radial distortion légère ;
* changement temporaire du comportement caméra.

NE PAS appliquer les mêmes effets partout.

Les petits coups doivent rester rapides.

Les attaques lourdes doivent paraître lourdes.

Les ultimes peuvent être beaucoup plus cinématiques.

---

# 6. VFX HIT SYNCHRONIZATION

Les VFX doivent apparaître exactement au moment du contact.

Synchroniser à travers :

* AnimNotifies ;
* gameplay events ;
* sockets ;
* traces ;
* collision ;
* hit confirmation.

Ne lance pas un impact simplement parce qu'une animation arrive approximativement à un certain temps.

Le système doit connaître le véritable contact.

---

# 7. SYSTÈME DE HIT REACTION

Améliorer les réactions adverses.

Prévoir notamment :

Light Hit

Medium Hit

Heavy Hit

Guard Hit

Counter Hit

Launch

Ground Bounce

Wall Impact

Knockdown

Stagger

Elemental Hit

Ultimate Hit.

La direction de réaction doit être cohérente avec la direction du coup.

---

# 8. BURNPANTHERA — IDENTITÉ GÉNÉRALE

BurnPanthera maîtrise :

**FEU → LAVE → MAGMA**

Ce ne sont pas simplement trois couleurs du même effet.

FEU :

* rapide ;
* agressif ;
* aérien ;
* explosif.

LAVE :

* liquide ;
* épaisse ;
* ruisselante ;
* visqueuse ;
* projetée.

MAGMA :

* dense ;
* extrêmement chaud ;
* lourd ;
* destructeur ;
* presque rocheux par endroits.

Son système doit être très personnel.

---

# 9. BURNPANTHERA — CHARGE DU CORPS

Elle peut imprégner ses attaques physiques de son élément.

Créer :

Fire Fist

Lava Fist

Magma Fist

Fire Kick

Lava Kick

Magma Kick

Fire Legs

Lava Legs

Magma Legs

Fire Arms

Lava Arms

Magma Arms.

L'élément doit sembler sortir de son corps.

Pas simplement être collé autour.

Pour le magma :

petite chaleur
→ braises
→ lave liquide
→ épaississement
→ magma concentré.

Pendant le mouvement :

la matière est arrachée par l'accélération.

Créer :

* trails ;
* splashes ;
* gouttes ;
* fragments ;
* chaleur ;
* fumée ;
* distortion ;
* impact.

---

# 10. BURNPANTHERA — FIREBALL

BurnPanthera peut envoyer depuis sa bouche une grande **boule de feu sphérique**, selon le principe général d'une technique Katon.

Créer :

### Anticipation

Accumulation de chaleur devant la bouche.

### Formation

Petit noyau incandescent.

### Expansion

Sphère de feu qui grossit.

### Projectile

La boule doit conserver une vraie structure tridimensionnelle.

Créer plusieurs couches :

CORE

INNER FLAME

OUTER FLAME

DISTORTION

SPARKS

EMBERS

TRAIL.

Elle ne doit PAS ressembler à un simple sprite orange.

---

# 11. BURNPANTHERA — MAGMA BALL

Créer une variante magma.

Plus :

* lente ;
* lourde ;
* liquide ;
* visqueuse ;
* massive.

Avec :

* gouttes qui s'arrachent ;
* zones sombres ;
* fissures incandescentes ;
* cœur brûlant ;
* énorme splash à l'impact.

---

# 12. BURNPANTHERA — ENVIRONMENT

Les attaques doivent pouvoir déclencher :

* brûlures au sol ;
* decals ;
* végétation brûlée ;
* eau transformée en vapeur ;
* fumée ;
* braises ;
* résidus magma temporaires.

Garde néanmoins le système performant.

---

# 13. MEYO — IDENTITÉ GÉNÉRALE

Meyo est une combattante d'EAU.

Mais elle ne doit absolument PAS donner l'impression d'utiliser simplement un pack générique de Suiton.

Son identité repose sur :

**EAU LIQUIDE + ARÊTES DE POISSON + PRÉDATEURS AQUATIQUES + PRESSION HYDRAULIQUE + CORAIL + DRAGON D'EAU.**

L'eau doit constamment sembler vivante.

Elle :

* coule ;
* ruisselle ;
* éclabousse ;
* se reconstruit ;
* suit ses mouvements.

---

# 14. MEYO — WATER SKELETAL ARMOR

Créer sa technique signature.

Meyo peut générer autour de son corps une sorte de petite armure/squelette aquatique.

Concept :

cela rappelle structurellement une présence de type "petite armure énergétique", mais elle est constituée d'une architecture originale :

**ARÊTES DE POISSON GÉANTES EN ÉNERGIE EAU.**

Créer autour de son corps :

* cage thoracique aquatique stylisée ;
* arêtes ;
* vertèbres ;
* structures de poisson ;
* plaques courbes ;
* énergie liquide.

Mais tout doit être :

**EAU LIQUIDE.**

Pas cristal.

Pas glace.

Pas os solide.

Les structures doivent :

* ruisseler ;
* perdre des gouttes ;
* onduler ;
* partiellement se désagréger ;
* se reconstruire immédiatement.

L'eau doit continuellement être en mouvement.

---

# 15. MEYO — WATER FOLLOW SYSTEM

Très important :

**L'EAU SUIT MEYO.**

Quand elle :

marche ;

court ;

dash ;

saute ;

attaque ;

tourne ;

esquive ;

l'eau autour d'elle doit conserver une inertie.

Créer une sorte de :

`WaterFollowField`

ou système équivalent.

Les volumes d'eau doivent présenter :

* retard ;
* stretch ;
* splash ;
* reconstruction ;
* changement de direction.

Cela doit accentuer sa vitesse et son élégance.

---

# 16. MEYO — ARME EN EAU

J'ai fourni une image de référence.

Utilise cette image comme référence principale de SILHOUETTE.

L'arme doit avoir :

* un manche que Meyo tient réellement ;
* une grande tête de poisson prédatrice avec mâchoire ouverte ;
* de grandes dents ;
* une longue colonne composée d'arêtes successives ;
* une longue structure flexible ;
* une extrémité pointue.

La silhouette générale doit respecter précisément ma référence.

MAIS :

l'arme de Meyo doit être constituée d'**EAU-ÉNERGIE**.

Elle doit :

* être transparente/bleutée ;
* ruisseler ;
* perdre des gouttes ;
* générer des splashes ;
* se déformer légèrement ;
* exploser partiellement lorsqu'elle frappe ;
* se reconstituer immédiatement.

Elle doit sembler à la fois :

arme physique

ET

eau vivante.

---

# 17. MEYO — COMBAT AVEC L'ARME

Créer le comportement complet.

Le manche reste solidement dans sa main.

Le corps aquatique de l'arme peut :

* fouetter ;
* courber ;
* pivoter ;
* s'étendre légèrement ;
* produire des arcs d'eau ;
* projeter des gouttes.

Quand l'arme frappe une autre arme ou un personnage :

**SPLASH VIOLENT**

→ dispersion partielle

→ réassemblage rapide des arêtes.

Cette reconstruction doit devenir une signature visuelle de Meyo.

---

# 18. MEYO — WATER PRESSURE CUTS

Meyo peut générer des attaques de **pression hydraulique tranchante**.

Créer plusieurs variantes :

Water Pressure Slash Small

Water Pressure Slash Horizontal

Water Pressure Slash Vertical

Water Pressure Crescent

Water Pressure Barrage.

Visuellement :

éviter les lasers bleus.

Je veux comprendre qu'il s'agit d'eau propulsée à une pression extrême.

Créer :

* cœur transparent ;
* bord plus clair ;
* fine couche de gouttelettes ;
* condensation ;
* splash au départ ;
* coupure extrêmement rapide.

Les attaques doivent sembler capables de trancher.

---

# 19. MEYO — VAGUES

Créer plusieurs capacités à base de vagues.

Small Combat Wave

Forward Wave

Rising Wave

Circular Wave

Counter Wave

Massive Wave.

Les vagues doivent pouvoir servir :

* attaque ;
* défense ;
* contrôle de zone ;
* transition de combo.

---

# 20. MEYO — CORAL TECHNIQUES

Ajouter une branche secondaire inspirée du concept de corail.

Mais créer une interprétation originale.

Meyo peut utiliser son eau pour faire apparaître temporairement :

* pics coralliens ;
* ramifications ;
* cages ;
* structures aquatiques-coralliennes ;
* impacts de corail.

Les structures doivent avoir une logique visuelle cohérente avec son royaume marin.

Créer par exemple :

Coral Spike

Coral Trap

Coral Burst

Coral Wave.

---

# 21. MEYO — WATER DRAGON

Meyo possède une technique majeure :

**GIANT WATER DRAGON.**

Créer un dragon gigantesque constitué d'eau.

Pas un simple mesh bleu.

Il doit être formé par :

* flux principal ;
* volumes secondaires ;
* mousse ;
* éclaboussures ;
* traînées ;
* gouttes ;
* vortex ;
* turbulences.

Le dragon doit pouvoir apparaître DURANT UN COMBO.

Exemple :

Meyo attaque physiquement

→ projette l'adversaire

→ utilise une vague

→ le dragon apparaît derrière elle

→ poursuit la cible

→ l'attrape ou la frappe

→ gigantesque splash.

La caméra doit suivre la séquence.

---

# 22. MEYO — AWAKENING

Créer un véritable état :

`Meyo_Awakening`

ou équivalent.

Lors de l'éveil :

l'armure d'arêtes aquatiques devient plus importante.

Elle obtient son arme aquatique complète.

L'eau l'entoure continuellement.

Certaines arêtes flottent autour d'elle.

Des courants orbitaux accompagnent les déplacements.

Les attaques deviennent plus puissantes.

Les Water Pressure Slashes deviennent plus grands.

Le dragon peut intervenir dans certains combos.

Mais :

NE CACHE PAS MEYO.

Sa silhouette doit toujours rester identifiable.

---

# 23. MEYO — AWAKENING TRANSFORMATION

Construire une vraie séquence visuelle :

silence court

→ gouttes remontant autour du corps

→ eau attirée vers Meyo

→ formation d'une spirale

→ apparition progressive des arêtes

→ cage aquatique

→ formation de l'arme

→ grosse impulsion d'eau

→ pose finale.

La caméra doit rendre cette transformation impressionnante.

---

# 24. PANTHÈRE NÉBULEUSE — IDENTITÉ

Panthère Nébuleuse est un maître de :

**VITESSE + CORPS-À-CORPS + VENT + DUPLICATION DE MOUVEMENT + ÉNERGIE OCCULTE.**

Son style de combat doit être extrêmement agressif.

Il ne doit PAS ressembler à un mage qui reste à distance.

Sa force principale est le combat rapproché.

Il utilise ses pouvoirs pour amplifier son corps-à-corps.

---

# 25. PANTHÈRE NÉBULEUSE — VITESSE

Créer un vrai langage visuel de déplacement.

Dash rapides.

Direction changes.

Instant movement.

After-images.

Mais les after-images ne doivent pas simplement être des clones transparents statiques.

Créer plusieurs étapes temporelles de son mouvement :

CURRENT POSITION

RECENT POSITION

OLDER POSITION

avec disparition extrêmement rapide.

Ajouter si nécessaire :

* compression de l'air ;
* lignes de vent ;
* débris ;
* petits vortex ;
* distorsion.

---

# 26. DUPLICATION DE COMBAT

Panthère Nébuleuse peut donner l'impression d'attaquer depuis plusieurs positions presque simultanément.

Exemple :

dash côté gauche

→ after-image

→ apparition droite

→ coup

→ disparition

→ apparition en hauteur

→ kick descendant

→ poursuite au sol.

Le joueur doit néanmoins pouvoir comprendre la séquence.

Ne transforme jamais cela en téléportations illisibles.

---

# 27. PANTHÈRE DE VENT

Technique signature majeure.

Créer autour de lui une **PANTHÈRE GÉANTE DE VENT TRANSPARENT**.

Cette créature n'est PAS un animal séparé.

Elle représente l'extension élémentaire du mouvement de Panthère Nébuleuse.

La panthère doit sembler constituée de :

* pression d'air ;
* vent transparent ;
* refraction ;
* lignes tranchantes ;
* vortex ;
* poussière entraînée ;
* condensation légère si nécessaire.

Elle doit être féroce.

---

# 28. WIND PANTHER COMBO

Pendant certains combos :

Panthère Nébuleuse frappe

→ la silhouette de panthère apparaît autour de lui

→ ses griffes passent devant ses poings

→ attaque synchronisée

→ disparition

→ réapparition pendant le coup suivant.

Lors d'un gros finisher :

la panthère peut se matérialiser complètement autour de lui

→ rugir visuellement

→ bondir avec lui

→ frapper la cible.

La créature doit rester transparente.

---

# 29. WIND CLAWS

Créer des griffes de vent autour de ses mains.

Elles doivent ressembler à de véritables surfaces d'air compressé.

Pas simplement des griffes bleues.

Créer :

Wind Claw L

Wind Claw R

Wind Claw Heavy

Wind Claw Cross Slash

Wind Claw Combo.

Elles doivent générer des traces tranchantes après ses mouvements.

---

# 30. WIND PROJECTILES

Panthère Nébuleuse peut lancer des projectiles d'air.

Créer :

Small Air Blade

Wind Disc

Pressure Projectile

Layered Wind Projectile

Wind Barrage.

Particularité :

les projectiles doivent être **majoritairement transparents**.

On les distingue grâce à :

* refraction ;
* couches d'air ;
* poussières ;
* petites lignes ;
* condensation périphérique ;
* distortion ;
* interaction environnementale.

---

# 31. LAYERED CUTTING WIND

Créer une attaque spéciale composée de plusieurs couches tranchantes d'air.

Exemple :

couche 1 rapide

couche 2 décalée

couche 3 plus large

couche 4 finale.

Cela donne une attaque qui découpe progressivement la zone.

---

# 32. ACID RAIN SECRET TECHNIQUE

Panthère Nébuleuse possède une technique secrète :

**PLUIE ACIDE.**

Créer une véritable séquence.

Le ciel doit réagir.

Mais ne transforme pas toute la map définitivement.

Séquence possible :

énergie monte

→ atmosphère qui s'assombrit localement

→ condensation étrange

→ gouttes apparaissent

→ pluie acide importante.

L'acide doit COULER DU CIEL.

Pas apparaître au sol.

Créer :

AcidRain_Drops

AcidRain_Splash

AcidRain_SurfaceReaction

AcidRain_Mist

AcidRain_Burn.

Selon les surfaces :

vapeur ;

fumée ;

corrosion temporaire ;

splash.

Le système doit rester optimisé.

---

# 33. RAYON OCCULTE VERT

Panthère Nébuleuse possède un masque intégré directement au torse de son maillage.

Ce masque fait partie du Skeletal Mesh.

Il peut envoyer un :

**RAYON D'ÉNERGIE OCCULTE VERTE.**

Inspecte précisément le maillage.

Identifie la position correcte du masque.

Créer un socket si nécessaire sans endommager le mesh.

Séquence :

masque activé

→ lumière interne verte

→ accumulation

→ énergie circulaire

→ compression

→ tir du rayon.

Le rayon doit avoir :

* core ;
* énergie extérieure ;
* turbulence ;
* particules ;
* éventuellement symboles abstraits seulement si cohérents avec sa DA ;
* impact violent.

NE FAIS PAS simplement un laser vert générique.

---

# 34. PANTHÈRE NÉBULEUSE — CORPS À CORPS

Sa qualité principale doit être son taijutsu.

Créer un système de combo beaucoup plus impressionnant.

Il doit utiliser :

punches

kicks

spinning kicks

elbows

knees

air combos

launchers

ground chase

direction changes

rapid pursuit.

Ses mouvements doivent exploiter tout son corps.

---

# 35. COMBO AÉRIEN

Créer une vraie architecture de combat aérien.

Launch opponent

→ jump pursuit

→ air hit

→ side reposition

→ second hit

→ wind panther hit

→ downward smash

→ ground impact.

La caméra doit monter avec eux.

Puis suivre la descente.

---

# 36. COMMON ELEMENTAL VFX FRAMEWORK

Créer un framework partagé.

Par exemple :

`BP_ElementalCombatVFXComponent`

avec des spécialisations :

`BP_BurnPantheraVFXComponent`

`BP_MeyoVFXComponent`

`BP_NebulaPantherVFXComponent`.

Le framework peut gérer :

Spawn VFX

Attach VFX

Stop VFX

Trails

Impacts

Character Aura

Environment Reaction

Charge

Projectile

Ultimate

Awakening.

---

# 37. COMMON IMPACT FRAMEWORK

Créer un gestionnaire d'impact.

Entrées possibles :

ElementType

AttackPower

HitDirection

SurfaceType

CharacterState

UltimateMultiplier.

Puis produire l'effet correspondant.

Fire

Lava

Magma

Water

WaterPressure

Coral

Wind

Acid

OccultEnergy.

---

# 38. VFX QUALITY

Ne remplis jamais l'écran simplement pour rendre le combat spectaculaire.

La priorité absolue est :

1. SILHOUETTE
2. MOUVEMENT
3. CONTACT
4. IMPACT
5. RÉACTION
6. VFX
7. DETAILS.

---

# 39. ENVIRONMENT REACTION FRAMEWORK

Créer une interface de réaction environnementale commune.

Par exemple :

`BPI_ElementReaction`.

Types possibles :

Fire

Magma

Water

HighPressureWater

Wind

Acid.

Surface :

Grass

Water

Sand

Rock

Wood

Metal

Character.

Les réactions restent visuelles et légères tant qu'un véritable système de destruction n'est pas nécessaire.

---

# 40. ATTACK DATA

Éviter de hardcoder toutes les attaques.

Créer éventuellement une structure ou Data Asset :

`DA_CombatAttack`

contenant :

AttackName

AttackType

Damage

HitType

Knockback

LaunchForce

HitStop

CameraProfile

VFXProfile

ImpactProfile

ElementType

ProjectileClass

ComboNext

CinematicPriority.

---

# 41. CINEMATIC COMBO EVENTS

Créer des événements pouvant temporairement prendre davantage le contrôle de la caméra lorsque nécessaire.

Exemples :

Dragon Summon

Magma Ultimate

Wind Panther Finisher

Acid Rain Secret

Awakening.

Mais le système doit retourner proprement à la caméra normale.

Pas de cuts brutaux inutiles.

---

# 42. ULTIMATE QUALITY

Les techniques secrètes peuvent utiliser une mise en scène plus poussée :

intro courte

→ préparation

→ attaque

→ impact intermédiaire

→ combo

→ finisher

→ réaction finale

→ retour gameplay.

Éviter les longues cinématiques qui empêchent trop longtemps de jouer.

---

# 43. NIAGARA MASTER MATERIALS

Créer des Master Materials adaptés à chaque famille :

M_Fire_Master

M_Lava_Master

M_Magma_Master

M_Water_Master

M_WaterEnergy_Master

M_WaterPressure_Master

M_Wind_Master

M_Acid_Master

M_OccultEnergy_Master.

Exposer des paramètres propres.

---

# 44. PERFORMANCE

Utiliser intelligemment :

GPU emitters ;

CPU emitters ;

ribbons ;

mesh particles ;

sprites ;

flipbooks ;

dynamic parameters ;

User Parameters ;

Niagara scalability ;

fixed bounds ;

culling ;

LOD.

Créer éventuellement :

Hero Quality

Gameplay Quality

Performance Quality.

---

# 45. NE PAS DÉPENDRE UNIQUEMENT DE SPRITES

Pour les effets les plus importants, combiner selon nécessité :

Niagara sprites

*

ribbons

*

meshes

*

procedural materials

*

simple geometry

*

Blueprint logic.

Les techniques signatures doivent donner une vraie sensation 3D.

---

# 46. BLENDER

Tu peux utiliser Blender si nécessaire pour :

* arme aquatique de Meyo ;
* structures d'arêtes ;
* mesh dragon ;
* meshes de vagues ;
* panthère de vent ;
* meshes VFX ;
* primitives personnalisées.

Mais les meshes doivent être construits pour servir les VFX.

Évite les modèles inutilement lourds.

---

# 47. IMAGE DE RÉFÉRENCE DE L'ARME DE MEYO

Analyse précisément l'image de référence que je t'ai fournie.

Construis une silhouette 3D fidèle :

* proportions globales ;
* longueur ;
* poignée ;
* tête prédatrice ;
* mâchoire ;
* dents ;
* colonne d'arêtes ;
* pointe terminale.

Puis transforme visuellement cette géométrie en **EAU VIVANTE** via shaders, Niagara et déformation.

L'image est une référence de FORME.

Elle n'est PAS une référence de matériau.

Chez Meyo :

**TOUT EST EN ÉNERGIE EAU LIQUIDE.**

---

# 48. TESTS OBLIGATOIRES

Ne considère aucun système terminé après sa création.

Pour chaque effet :

Create

→ Compile

→ Launch Unreal

→ PIE

→ Test attack

→ Observe camera

→ Observe character

→ Observe opponent

→ Observe environment

→ Correct timing

→ Correct size

→ Correct emissive

→ Correct color

→ Correct opacity

→ Correct bounds

→ Correct performance.

---

# 49. COMBAT READABILITY TEST

Pour chaque combo, pose-toi ces questions :

Puis-je voir le personnage ?

Puis-je voir l'adversaire ?

Puis-je comprendre le mouvement ?

Puis-je identifier l'attaque ?

Puis-je voir le contact ?

Puis-je comprendre pourquoi l'adversaire est projeté ?

Puis-je suivre la continuation du combo ?

Si NON :

corrige caméra / animation / VFX / timing.

---

# 50. PREMIER VERTICAL SLICE — BURNPANTHERA

Commence par créer :

Magma Fist

→ Magma Punch

→ Magma Trail

→ Magma Hit

→ Knockback

→ Magma Residue.

Puis :

Mouth Fireball

→ projectile

→ cinematic tracking léger

→ impact.

---

# 51. DEUXIÈME VERTICAL SLICE — MEYO

Créer :

Water Skeleton Armor

→ Water Weapon

→ mouvement de l'arme

→ impact splash

→ reconstruction.

Puis :

Water Pressure Slash

→ hit

→ reaction.

Puis :

Water Dragon Combo.

Tester également le début de son Awakening.

---

# 52. TROISIÈME VERTICAL SLICE — PANTHÈRE NÉBULEUSE

Créer :

High Speed Dash

→ rapid punch

→ wind trail

→ reposition

→ kick

→ Wind Panther apparition

→ Panther Combo

→ Heavy Impact.

Puis :

Wind Projectile.

Puis :

Chest Mask Green Occult Beam.

---

# 53. VERTICAL SLICE CINÉMATIQUE

Une fois les trois systèmes fonctionnels :

créer trois courtes séquences de démonstration en combat réel.

### BurnPanthera

dash

→ magma punch

→ kick

→ fireball

→ explosion.

### Meyo

water armor

→ arme

→ physical combo

→ pressure slash

→ wave

→ water dragon.

### Panthère Nébuleuse

instant movement

→ melee combo

→ after-images

→ wind claws

→ wind panther

→ finisher.

Je dois pouvoir comprendre parfaitement chaque seconde du combat.

---

# 54. OBJECTIF QUALITÉ

Ne cherche pas seulement :

"Does it work?"

Cherche :

"Would this look professional in a commercial anime fighting game?"

Si la réponse est non :

continue à améliorer.

---

# 55. PRIORITÉ ABSOLUE À L'ANIMATION

Un superbe VFX sur une mauvaise animation restera mauvais.

Si une attaque manque :

* vitesse ;
* anticipation ;
* follow-through ;
* poids ;
* lisibilité ;
* impact ;

corrige également sa présentation de combat.

Les VFX doivent amplifier le mouvement.

Ils ne doivent pas le remplacer.

---

# 56. INTÉGRATION AVEC LES ANIMATIONS EXISTANTES

Utilise :

AnimNotifies

AnimNotifyStates

Montages

Motion Warping

Root Motion si approprié

IK

Control Rig si nécessaire

pour que les VFX restent synchronisés.

---

# 57. DÉPLACEMENTS DE COMBAT

Améliore si nécessaire :

dash ;

side dash ;

pursuit dash ;

jump chase ;

air recovery ;

landing ;

instant reposition ;

combo chase.

Le déplacement doit donner l'impression que les personnages sont de véritables combattants extrêmement rapides.

---

# 58. CONTACT PHYSIQUE

Ne fais pas des personnages qui frappent l'air à 50 cm de l'adversaire.

Les animations, warping ou systèmes de repositionnement doivent permettre un véritable contact visuel.

Corriger la distance avant impact lorsque nécessaire.

---

# 59. ÉCHELLE DES EFFETS

Les effets doivent respecter la puissance.

Light punch :

petit impact.

Heavy elemental punch :

impact moyen.

Special :

grand impact.

Ultimate :

effet massif.

Ne fais pas une explosion nucléaire à chaque coup.

Sinon les attaques puissantes n'auront plus aucune valeur.

---

# 60. COHÉRENCE PERSONNAGE

Même sans voir le personnage pendant une fraction de seconde, je dois pouvoir deviner à qui appartient le pouvoir.

BurnPanthera :

FEU / LAVE / MAGMA.

Meyo :

EAU / ARÊTES / PRESSION / PRÉDATEURS MARINS.

Panthère Nébuleuse :

VENT / VITESSE / PANTHÈRE / ÉNERGIE OCCULTE.

---

# 61. RÈGLE IMPORTANTE : NE PAS CRÉER TROIS PACKS GÉNÉRIQUES

Ces personnages doivent avoir chacun leur propre langage VFX.

Je ne veux pas :

Fire Pack + Water Pack + Wind Pack.

Je veux :

**BurnPanthera VFX**

**Meyo VFX**

**Panthère Nébuleuse VFX**.

---

# 62. OBJECTIF FINAL DU SYSTÈME DE COMBAT

Je veux des combats qui semblent réellement chorégraphiés.

On ne regarde pas simplement :

personnage A attaque

→ particule

→ personnage B perd des PV.

On voit :

intention

→ déplacement

→ technique

→ interaction

→ impact

→ conséquence

→ poursuite

→ contre-attaque.

---

# 63. AUTONOMIE

Tu peux de manière autonome :

créer ;

modifier ;

compiler ;

tester ;

ouvrir Unreal ;

utiliser Blender ;

créer des meshes ;

créer Niagara ;

créer Materials ;

créer Blueprints ;

modifier les Animation Blueprints ;

créer composants ;

créer Data Assets ;

ajouter AnimNotifies ;

tester PIE ;

corriger bugs ;

profiler ;

optimiser.

Mais ne modifie jamais arbitrairement une partie fonctionnelle du projet sans comprendre d'abord son architecture.

---

# 64. NE T'ARRÊTE PAS APRÈS UNE PREMIÈRE VERSION

Ta première implémentation est un prototype.

Observe-la réellement.

Puis effectue plusieurs passes :

PASS 1 — Fonctionnel

PASS 2 — Timing

PASS 3 — Animation

PASS 4 — Shapes

PASS 5 — Material

PASS 6 — Impact

PASS 7 — Camera

PASS 8 — Polish

PASS 9 — Performance.

---

# 65. DEFINITION OF DONE

Une technique n'est considérée TERMINÉE que si :

* elle fonctionne ;
* elle est intégrée ;
* l'adversaire réagit correctement ;
* le VFX correspond exactement à l'action ;
* la caméra permet de suivre l'action ;
* le personnage reste identifiable ;
* les effets ne cachent pas le combat ;
* l'environnement réagit si nécessaire ;
* elle est performante ;
* elle fonctionne dans une vraie séquence de combat.

---

# 66. COMMENCE MAINTENANT

Commence par :

1. analyser le projet ;
2. identifier BurnPanthera, Meyo et Panthère Nébuleuse ;
3. identifier leurs Blueprints / classes ;
4. identifier leurs Skeletons ;
5. analyser leurs animations ;
6. analyser le combat actuel ;
7. analyser la caméra actuelle ;
8. analyser les Niagara existants ;
9. établir les dépendances ;
10. créer une sauvegarde logique des éléments qui seront modifiés.

Puis réalise les trois vertical slices.

Ne construis PAS tout en parallèle sans validation.

Ordre :

### PHASE A

Architecture commune combat/VFX/camera.

### PHASE B

BurnPanthera vertical slice.

### PHASE C

Meyo vertical slice.

### PHASE D

Panthère Nébuleuse vertical slice.

### PHASE E

Combat Camera Director.

### PHASE F

Combos avancés.

### PHASE G

Awakenings et techniques secrètes.

### PHASE H

Polish et optimisation.

L'objectif final est que **les personnages, animations, VFX, caméra, impacts et réactions donnent l'impression d'appartenir à un seul système de combat professionnel**, et non à une collection d'assets assemblés.
