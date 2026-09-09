"""Editor-side matching helpers. Operate on a rig instance, never save assets."""
import unreal,re

def item(pin):
    m=re.search(r'Name="([^"]+)"',str(pin.get_default_value()))
    assert m, str(pin.get_default_value())
    return m.group(1)

def keys(h,kind):
    return {str(k.name):k for k in h.get_all_keys() if kind in str(k.type).upper()}

def weight(rig,name,value):
    h=rig.get_hierarchy()
    h.set_control_value(keys(h,'CONTROL')[name],unreal.RigHierarchy.make_control_value_from_float(value))

def match(rig,bp):
    h=rig.get_hierarchy();bones=keys(h,'BONE');controls=keys(h,'CONTROL');results=[]
    for model in bp.get_all_models():
        nodes={str(n.get_node_path()):n for n in model.get_nodes()}
        def pins(n):return {str(p.get_name()):p for p in n.get_pins()}
        def source_control(pin):
            source=list(pin.get_linked_source_pins());assert len(source)==1
            getter=nodes[str(source[0].get_pin_path()).split('.')[0]]
            gp=pins(getter)
            assert str(gp['Space'].get_default_value())=='GlobalSpace'
            return item(gp['Item'])
        for name,n in nodes.items():
            p=pins(n)
            if str(n.get_node_title())=='Set Transform' and not name.startswith('AWG_Apply_'):
                b=item(p['Item']);c=source_control(p['Value'])
                assert b in bones,(b,'missing bone')
                h.set_global_transform(controls[c],h.get_global_transform(bones[b],False),False,True)
                results.append({'bone':b,'control':c})
            elif name.startswith('AWG_Solve_'):
                label=name.replace('AWG_Solve_','')
                side='Left' if label.endswith('_L') else 'Right'
                a,b,c=[side+x for x in (('UpLeg','Leg','Foot') if label.startswith('Leg') else ('Arm','ForeArm','Hand'))]
                ec=source_control(p['Effector']);pc=source_control(p['PoleVector'])
                ta,tb,tc=[h.get_global_transform(bones[k],False) for k in (a,b,c)]
                A,B,C=ta.translation,tb.translation,tc.translation
                axis=C-A; assert axis.dot(axis)>1e-8
                projection=A+axis*((B-A).dot(axis)/axis.dot(axis))
                direction=B-projection
                assert direction.length()>1e-4,'Straight chain: retain a deliberate bend before matching'
                pole=B+direction/direction.length()*((B-A).length()+(C-B).length())*0.6
                h.set_global_transform(controls[ec],tc,False,True)
                pt=h.get_global_transform(controls[pc],False);pt.translation=pole
                h.set_global_transform(controls[pc],pt,False,True)
                results.append({'bone':c,'control':ec,'pole':pc})
    return results