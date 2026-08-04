# -*- coding: utf-8 -*-
"""Tentative REELLE d'edition d'un Niagara System par script, etape par etape.

Chaque etape est isolee et rapporte son erreur exacte, pour pouvoir dire
precisement laquelle bloque et pourquoi.

  1. duplication par Editor Asset Subsystem
  2. chargement de la copie
  3. acces aux emitter handles
  4. acces aux renderer properties
  5. modification du champ Material
  6. sauvegarde du package
  7. relecture de verification
"""
import unreal

SRC = "/Game/NiagaraExamples/FX_Explosions/NS_Dirt_Explosion_Small"
DST = "/Game/AWG/Duplicated/NS_AWG_Dirt_Explosion_Small_DIAGNOSTIC"
VARIANTE = "/Game/AWG/Materials/VFX/MI_AWG_ExplosionRoil_VarianteA"


def dire(m):
    unreal.log_warning("[NIED] " + m)


def essai(nom, fn):
    try:
        r = fn()
        dire("OK   %s -> %s" % (nom, str(r)[:120]))
        return r
    except Exception as e:
        dire("ECHEC %s -> %s: %s" % (nom, type(e).__name__, str(e)[:200]))
        return None


# ---- 1. duplication --------------------------------------------------------
eas = unreal.get_editor_subsystem(unreal.EditorAssetSubsystem)
if eas.does_asset_exist(DST):
    eas.delete_asset(DST)
copie = essai("1. EditorAssetSubsystem.duplicate_asset",
              lambda: eas.duplicate_asset(SRC, DST))
if copie is None:
    copie = essai("1bis. EditorAssetLibrary.duplicate_asset",
                  lambda: unreal.EditorAssetLibrary.duplicate_asset(SRC, DST))
if copie is None:
    copie = essai("1ter. AssetTools.duplicate_asset",
                  lambda: unreal.AssetToolsHelpers.get_asset_tools().duplicate_asset(
                      DST.split("/")[-1], DST.rsplit("/", 1)[0],
                      unreal.EditorAssetLibrary.load_asset(SRC)))

# ---- 2. chargement ---------------------------------------------------------
sysobj = essai("2. chargement de la copie",
               lambda: unreal.EditorAssetLibrary.load_asset(DST))
if sysobj is None:
    dire("NIED FIN (bloque a l'etape 2)")
    raise SystemExit

# ---- 3. emitter handles ----------------------------------------------------
dire("3. proprietes visibles sur le NiagaraSystem:")
props = [n for n in dir(sysobj) if not n.startswith("_")]
dire("   %s" % ", ".join(sorted(props))[:600])
for nom in ("emitter_handles", "emitter_handle", "emitters", "system_spawn_script"):
    essai("3. get_editor_property('%s')" % nom,
          lambda n=nom: sysobj.get_editor_property(n))

# ---- 4. recherche des renderers par les sous-objets du paquet ---------------
dire("4. recherche des renderers dans le paquet")
paquet = essai("4. load_package", lambda: unreal.load_package(DST))
renderers = []
if paquet is not None:
    def collecte():
        trouves = []
        for o in unreal.get_objects_with_outer(paquet, True):
            cn = o.get_class().get_name()
            if "RendererProperties" in cn:
                trouves.append(o)
        return trouves
    renderers = essai("4. get_objects_with_outer -> RendererProperties", collecte) or []

if not renderers:
    def collecte2():
        trouves = []
        for o in unreal.ObjectIterator():
            try:
                if "RendererProperties" in o.get_class().get_name() and \
                        DST.split("/")[-1] in o.get_path_name():
                    trouves.append(o)
            except Exception:
                pass
        return trouves
    renderers = essai("4bis. ObjectIterator", collecte2) or []

dire("4. renderers trouves: %d" % len(renderers))
cible = None
for r in renderers:
    m = None
    try:
        m = r.get_editor_property("material")
    except Exception:
        pass
    dire("   %s | classe=%s | material=%s"
         % (r.get_name(), r.get_class().get_name(), m.get_name() if m else "-"))
    if m and "ExplosionRoil" in m.get_name():
        cible = r

# ---- 5. modification -------------------------------------------------------
if cible is None:
    dire("5. AUCUN renderer portant MI_ExplosionRoil_8x8 n'a ete atteint")
else:
    nouveau = unreal.EditorAssetLibrary.load_asset(VARIANTE)
    essai("5. cible.modify()", lambda: cible.modify())
    essai("5. set_editor_property('material')",
          lambda: cible.set_editor_property("material", nouveau))
    # ---- 6. sauvegarde -----------------------------------------------------
    essai("6. save_asset", lambda: unreal.EditorAssetLibrary.save_asset(DST, True))
    # ---- 7. relecture ------------------------------------------------------
    unreal.EditorAssetLibrary.load_asset(DST)
    for r in (unreal.get_objects_with_outer(unreal.load_package(DST), True) or []):
        if "RendererProperties" in r.get_class().get_name():
            try:
                m = r.get_editor_property("material")
                dire("7. VERIFICATION %s -> material=%s"
                     % (r.get_name(), m.get_name() if m else "-"))
            except Exception:
                pass
dire("NIED FIN")
