"""Editor matching on a rig instance; no asset writes or gameplay evaluation.
Preflight the complete selection before moving any control. None selects all groups.
"""
import math
import re
import unreal

GROUPS = ('Body', 'Arm_L', 'Arm_R', 'Leg_L', 'Leg_R')


def item(pin):
    found = re.search(r'Name="([^"]+)"', str(pin.get_default_value()))
    if not found:
        raise ValueError('Missing item name: ' + str(pin.get_default_value()))
    return found.group(1)


def keys(h, kind):
    return {str(k.name): k for k in h.get_all_keys() if kind in str(k.type).upper()}


def weight(rig, name, value):
    if not math.isfinite(value):
        raise ValueError('Influence must be finite')
    h = rig.get_hierarchy()
    h.set_control_value(keys(h, 'CONTROL')[name], unreal.RigHierarchy.make_control_value_from_float(value))


def bone_group(name):
    if not name.startswith(('Left', 'Right')):
        return 'Body'
    side = 'L' if name.startswith('Left') else 'R'
    part = 'Leg' if any(word in name for word in ('Leg', 'Foot')) else 'Arm'
    return part + '_' + side


def pole_position(a, b, c, previous):
    """Keep the previous bend plane near extension; never invent a world axis."""
    axis = c - a
    if axis.length() < 1e-4:
        raise ValueError('Collapsed chain: root and effector coincide')
    axis = axis / axis.length()
    length = (b - a).length() + (c - b).length()
    if min((b - a).length(), (c - b).length()) < 1e-4:
        raise ValueError('Collapsed chain segment')
    direction = b - a - axis * (b - a).dot(axis)
    source = 'pose'
    if direction.length() < max(1e-4, length * 1e-4):
        direction = previous - b - axis * (previous - b).dot(axis)
        source = 'previous_pole'
        if direction.length() < max(1e-4, length * 1e-4):
            raise ValueError('Straight chain with no usable previous pole; establish a bend plane')
    return b + direction / direction.length() * length * 0.6, source


def match(rig, bp, selection=None, modes=('FK', 'IK')):
    selected = set(GROUPS if selection is None else ([selection] if isinstance(selection, str) else selection))
    modes = set([modes] if isinstance(modes, str) else modes)
    if not selected or not selected.issubset(GROUPS):
        raise ValueError('Unknown or empty group selection: ' + str(selected))
    if not modes or not modes.issubset({'FK', 'IK'}):
        raise ValueError('Modes must be FK and/or IK')
    if selected == {'Body'} and modes == {'IK'}:
        raise ValueError('Body has no IK solver')
    h = rig.get_hierarchy()
    bones, controls = keys(h, 'BONE'), keys(h, 'CONTROL')
    plan, results = [], []
    for model in bp.get_all_models():
        nodes = {str(n.get_node_path()): n for n in model.get_nodes()}
        def pins(n):
            return {str(p.get_name()): p for p in n.get_pins()}
        def source_control(pin):
            source = list(pin.get_linked_source_pins())
            if len(source) != 1:
                raise ValueError('Expected a single transform reader')
            getter = nodes[str(source[0].get_pin_path()).split('.')[0]]
            gp = pins(getter)
            if str(gp['Space'].get_default_value()) != 'GlobalSpace':
                raise ValueError('Matching requires GlobalSpace readers')
            return item(gp['Item'])
        for name, node in nodes.items():
            p = pins(node)
            if 'FK' in modes and str(node.get_node_title()) == 'Set Transform' and not name.startswith('AWG_Apply_'):
                bone = item(p['Item'])
                group = bone_group(bone)
                if group not in selected:
                    continue
                control = source_control(p['Value'])
                plan.append((controls[control], h.get_global_transform(bones[bone], False)))
                results.append({'group': group, 'mode': 'FK', 'bone': bone, 'control': control})
            elif 'IK' in modes and name.startswith('AWG_Solve_'):
                label = name.replace('AWG_Solve_', '')
                if label not in selected:
                    continue
                side = 'Left' if label.endswith('_L') else 'Right'
                a, b, c = [side + suffix for suffix in (('UpLeg', 'Leg', 'Foot') if label.startswith('Leg') else ('Arm', 'ForeArm', 'Hand'))]
                ec, pc = source_control(p['Effector']), source_control(p['PoleVector'])
                ta, tb, tc = [h.get_global_transform(bones[k], False) for k in (a, b, c)]
                pt = h.get_global_transform(controls[pc], False)
                position, source = pole_position(ta.translation, tb.translation, tc.translation, pt.translation)
                pt.translation = position
                plan.extend([(controls[ec], tc), (controls[pc], pt)])
                results.append({'group': label, 'mode': 'IK', 'bone': c, 'control': ec, 'pole': pc, 'pole_source': source})
    if not plan:
        raise ValueError('Selection found no controls')
    original = [(key, h.get_global_transform(key, False)) for key, _ in plan]
    try:
        for key, transform in plan:
            # Preserve every unselected child control in world space.
            h.set_global_transform(key, transform, False, False)
    except Exception:
        for key, transform in reversed(original):
            h.set_global_transform(key, transform, False, False)
        raise
    return results