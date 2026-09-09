# -*- coding: utf-8 -*-
"""L'arene de combat : une plage COUPEE PAR UN LAGON.

POURQUOI REBATIR LA PLAGE

L'arene precedente avait bien une mer, mais a 41 m du centre — soit 26 m
au-dela du rayon jouable. C'etait un fond d'ecran : aucun combattant ne
pouvait l'atteindre, donc marcher sur l'eau n'y voulait rien dire.

Ici le rivage TRAVERSE l'aire de jeu. Le lagon occupe environ un tiers de
la surface. Consequence directe sur le duel :

  - Meyo dispose d'un tiers de terrain que personne d'autre ne peut fouler.
    Elle s'y met hors d'atteinte, elle en revient quand elle veut.
  - BurnPanthera et la Panthere se battent sur les deux tiers restants, et
    peuvent y etre ACCULEES : dos au lagon, il ne reste que le contournement.
  - Le rivage n'est pas droit. Il ondule, ce qui creuse deux criques et pousse
    deux avancees de sable — de vrais pieges de position, pas une ligne.

ACCORD AVEC LE CODE — REGLE IMPERATIVE

Les trois nombres ci-dessous sont DUPLIQUES dans AWGTerrain.cpp, qui decide
en jeu de ce qui porte un combattant. Le maillage montre, le code tranche :
s'ils divergent, on voit de l'eau la ou le jeu croit du sable. Toute
modification se fait DES DEUX COTES, dans le meme mouvement.

    rayon jouable   17.00 m   <-> AWGTerrain::Rayon        = 1700 cm
    rivage          -4.50 m   <-> RivageY : -450 cm
    ondulation       2.50 m   <-> RivageY : 250 cm, periode X/380 cm

Sortie : SM_Lagon_Sol.fbx    (sable + fond du lagon, collision)
         SM_Lagon_Eau.fbx    (surface de l'eau, collision : Meyo marche dessus)
         SM_Lagon_Bordure.fbx (dunes et rochers, decor)
"""
import sys, os, math, random, bpy
from mathutils import Vector

def dire(m):
    print("AWG_LG " + m); sys.stdout.flush()

a = sys.argv[sys.argv.index("--") + 1:]
OUT = a[0]

# --- LES TROIS NOMBRES PARTAGES AVEC AWGTerrain.cpp (en metres) ---
RAYON_JEU = 17.00
RIVAGE_Y = -4.50
ONDULATION = 2.50
PERIODE = 3.80          # X/3.80 en metres == X/380 en centimetres

RAYON_TOTAL = 105.0     # la dalle deborde largement du champ de camera
PROFONDEUR = 1.20       # fond du lagon sous la surface : on y a pied, de peu
PENTE = 3.20            # distance sur laquelle le fond descend depuis la rive

random.seed(11)
bpy.ops.wm.read_factory_settings(use_empty=True)


def rivage_unreal(x_cm):
    """Le rivage TEL QUE LE JEU LE CONNAIT, en centimetres.
    Copie exacte de AWGTerrain::RivageY. C'est la reference."""
    return RIVAGE_Y * 100.0 + ONDULATION * 100.0 * math.sin(x_cm / (PERIODE * 100.0))


def rivage(x):
    """Le meme rivage, EN REPERE BLENDER, en metres.

    L'export FBX inverse l'axe Y : Blender est droitier, Unreal gaucher, et
    la conversion donne (x, y, z)_blender -> (x, -y, z)_unreal. Mesure faite
    le 08/09 sur les bornes du maillage importe : la bordure, batie du cote
    +Y dans Blender, arrivait centree a Y = -1405 dans Unreal.

    Le jeu est l'autorite : AWGTerrain decide de qui marche ou, et son
    rivage est exprime en repere Unreal. C'est donc ICI qu'on absorbe
    l'inversion, en batissant le lagon du cote oppose. Apres import il
    retombe exactement sur la formule du code.
    """
    return -(RIVAGE_Y + ONDULATION * math.sin(x / PERIODE))


def tris(o):
    return sum(len(p.vertices) - 2 for p in o.data.polygons)


def exporter(o, nom, chemin, budget):
    bpy.ops.object.select_all(action="DESELECT")
    o.select_set(True)
    bpy.context.view_layer.objects.active = o
    n0 = tris(o)
    if n0 > budget:
        m = o.modifiers.new("dec", "DECIMATE")
        m.ratio = budget / float(n0)
        bpy.ops.object.modifier_apply(modifier=m.name)
    if not o.data.uv_layers:
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.uv.smart_project(angle_limit=1.15, island_margin=0.02)
        bpy.ops.object.mode_set(mode="OBJECT")
    bpy.ops.export_scene.fbx(filepath=chemin, use_selection=True,
        object_types={"MESH"}, add_leaf_bones=False, bake_anim=False,
        apply_unit_scale=True, apply_scale_options="FBX_SCALE_NONE",
        mesh_smooth_type="FACE")
    dire("EXPORT %-16s %6d -> %6d triangles  (%s)"
         % (nom, n0, tris(o), os.path.basename(chemin)))


# ------------------------------------------------- 1. le sol (sable + fond)
# Une seule dalle : le sable et le fond du lagon sont le meme terrain, l'un
# emerge et l'autre non. Les separer creerait une couture au rivage, la ou
# l'oeil se pose justement.
bpy.ops.mesh.primitive_grid_add(x_subdivisions=170, y_subdivisions=170,
                                size=RAYON_TOTAL * 2)
sol = bpy.context.active_object
sol.name = "Lagon_Sol"

plats = 0
for v in sol.data.vertices:
    x, y = v.co.x, v.co.y
    d = math.hypot(x, y)
    ry = rivage(x)

    # Cote lagon = y > rivage EN REPERE BLENDER (voir rivage() : l'axe Y
    # s'inverse a l'export, le lagon se batit donc du cote oppose a celui
    # qu'il occupera en jeu).
    if y > ry:
        # le fond descend depuis la rive puis se stabilise. Lissage en S
        # pour qu'aucune arete ne trahisse le raccord sous l'eau.
        t = min((y - ry) / PENTE, 1.0)
        s3 = t * t * (3.0 - 2.0 * t)
        v.co.z = -PROFONDEUR * s3
        if d > RAYON_JEU:
            # au-dela de l'aire de jeu, le fond plonge vers le large
            u = min((d - RAYON_JEU) / (RAYON_TOTAL - RAYON_JEU), 1.0)
            v.co.z -= 6.0 * (u * u * (3.0 - 2.0 * u))
        v.co.z += random.uniform(-0.02, 0.02)
        continue

    if d <= RAYON_JEU:
        v.co.z = 0.0                      # sable de combat : parfaitement plat
        plats += 1
        continue

    # au-dela du disque, cote terre : les dunes montent et ferment l'arene
    t = min((d - RAYON_JEU) / (RAYON_TOTAL - RAYON_JEU), 1.0)
    s3 = t * t * (3.0 - 2.0 * t)
    h = 9.0 * s3
    h += 1.4 * s3 * math.sin(x * 0.14) * math.cos(y * 0.11)
    v.co.z = h + random.uniform(-0.04, 0.04) * t

sol.data.update()
bpy.ops.object.shade_smooth()
dire("sol : %d triangles, %d sommets de sable a Z=0 exact" % (tris(sol), plats))

# ------------------------------------------------------- 2. la surface d'eau
# Elle ne couvre QUE le lagon, sinon elle recouvrirait le sable et les deux
# plans se disputeraient le meme Z. On la pose 1.5 cm au-dessus du sable pour
# qu'elle vienne LECHER la rive sans clignoter contre elle : invisible a
# l'oeil, et bien en dessous de la hauteur de marche, donc sans effet sur
# les appuis.
bpy.ops.mesh.primitive_grid_add(x_subdivisions=90, y_subdivisions=60,
                                size=RAYON_TOTAL * 2)
eau = bpy.context.active_object
eau.name = "Lagon_Eau"
for v in eau.data.vertices:
    v.co.z = 0.015

# on supprime tout ce qui deborde sur le sable : le maillage s'arrete au
# rivage, decale d'une petite marge vers la terre pour couvrir la frange.
bpy.ops.object.mode_set(mode="OBJECT")
a_garder = []
for p in eau.data.polygons:
    c = p.center
    a_garder.append(c.y > rivage(c.x) - 0.35)
bpy.ops.object.mode_set(mode="EDIT")
bpy.ops.mesh.select_all(action="DESELECT")
bpy.ops.object.mode_set(mode="OBJECT")
for p, garde in zip(eau.data.polygons, a_garder):
    p.select = not garde
bpy.ops.object.mode_set(mode="EDIT")
bpy.ops.mesh.delete(type="FACE")
bpy.ops.object.mode_set(mode="OBJECT")
# les sommets orphelins restent sinon dans le fichier exporte
bpy.ops.object.mode_set(mode="EDIT")
bpy.ops.mesh.select_all(action="SELECT")
bpy.ops.mesh.delete_loose()
bpy.ops.object.mode_set(mode="OBJECT")
bpy.ops.object.shade_smooth()
dire("eau : %d triangles, surface a Z=+0.015 (le code la lit a Z=0)"
     % tris(eau))

# ------------------------------------------------ 3. bordure : rochers, terre
# Uniquement du cote terre et sur les flancs : rien ne doit boucher la vue
# du lagon, qui est l'information de lecture principale de l'arene.
rochers = []
for i in range(16):
    ang = (i / 16.0) * 2.0 * math.pi
    px = math.cos(ang)
    py = math.sin(ang)
    if py > 0.25:
        continue                     # secteur du lagon : degage
    r = RAYON_JEU + random.uniform(3.0, 12.0)
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2,
        radius=random.uniform(1.1, 3.1), location=(px * r, py * r, 0.0))
    o = bpy.context.active_object
    o.name = "Rocher_%02d" % i
    o.scale = (1.0, random.uniform(0.7, 1.4), random.uniform(0.5, 0.95))
    o.rotation_euler = (0, 0, random.uniform(0, 6.28))
    bpy.ops.object.transform_apply(rotation=True, scale=True)
    for v in o.data.vertices:
        v.co += Vector([random.uniform(-0.24, 0.24) for _ in range(3)])
    zmin = min((o.matrix_world @ v.co).z for v in o.data.vertices)
    o.location.z -= zmin + random.uniform(0.2, 0.6)
    bpy.ops.object.transform_apply(location=True)
    bpy.ops.object.shade_flat()
    rochers.append(o)

bpy.ops.object.select_all(action="DESELECT")
for o in rochers:
    o.select_set(True)
bpy.context.view_layer.objects.active = rochers[0]
bpy.ops.object.join()
bordure = bpy.context.active_object
bordure.name = "Lagon_Bordure"
dire("bordure : %d rochers, %d triangles" % (len(rochers), tris(bordure)))

# ---------------------------------------------------------- verification
# On revalide la regle d'accord avant d'exporter : un point au centre doit
# etre du sable, un point loin derriere le rivage doit etre de l'eau.
# La conversion d'axe doit tenir : le rivage Blender est l'oppose exact du
# rivage que le code lira en jeu, et le centre de l'arene reste du sable.
assert abs(rivage(0.0) * 100.0 + rivage_unreal(0.0)) < 1e-6, \
    "le rivage Blender n'est plus l'oppose du rivage Unreal"
assert 0.0 < rivage(0.0), "le centre de l'arene doit etre du sable"
for x_essai in (-1500.0, -700.0, 0.0, 700.0, 1500.0):
    assert abs(rivage(x_essai / 100.0) * 100.0 + rivage_unreal(x_essai)) < 1e-4, \
        "desaccord de rivage a X=%.0f cm" % x_essai
surface_eau = sum(1 for v in sol.data.vertices
                  if math.hypot(v.co.x, v.co.y) <= RAYON_JEU
                  and v.co.y > rivage(v.co.x))
surface_tot = sum(1 for v in sol.data.vertices
                  if math.hypot(v.co.x, v.co.y) <= RAYON_JEU)
dire("part du lagon dans l'aire de jeu : %.0f %%"
     % (100.0 * surface_eau / max(1, surface_tot)))

def verifier_platitude(o):
    """La decimation reduit le nombre de sommets ; elle ne doit pas creuser
    l'aire de combat. Un sable qui ondule de quelques centimetres suffit a
    faire accrocher les appuis et a decaler les pieds des animations."""
    pire = 0.0
    for v in o.data.vertices:
        if math.hypot(v.co.x, v.co.y) <= RAYON_JEU and v.co.y < rivage(v.co.x) - 0.5:
            pire = max(pire, abs(v.co.z))
    dire("platitude du sable apres decimation : ecart max %.1f cm" % (pire * 100.0))
    assert pire < 0.03, "le sable de combat n'est plus plat (%.1f cm)" % (pire * 100)


exporter(sol, "Lagon_Sol", "%s/SM_Lagon_Sol.fbx" % OUT, 24000)
verifier_platitude(sol)
exporter(eau, "Lagon_Eau", "%s/SM_Lagon_Eau.fbx" % OUT, 3000)
exporter(bordure, "Lagon_Bordure", "%s/SM_Lagon_Bordure.fbx" % OUT, 9000)
dire("FIN")
