# T1b：把三种 GLB 再导回 Blender，检查可编辑性（交付格式兼容性）
import bpy, json, os
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); out=[]
for ver in ['raw','q','mo']:
    for k in [a['key'] for a in json.load(open(os.path.join(ROOT,'trials','t1_out.json')))['assets']]:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        try:
            bpy.ops.import_scene.gltf(filepath=os.path.join(ROOT,'models',ver,k+'.glb'))
            objs=[o for o in bpy.context.scene.objects if o.type=='MESH']
            tris=0
            for o in objs:
                o.data.calc_loop_triangles(); tris+=len(o.data.loop_triangles)
            out.append(dict(ver=ver,key=k,ok=True,objects=len(objs),tris=tris,mats=sorted({m.name for o in objs for m in o.data.materials if m})))
        except Exception as e:
            out.append(dict(ver=ver,key=k,ok=False,err=str(e).strip().splitlines()[-1][:160]))
json.dump(out,open(os.path.join(ROOT,'trials','t1b_out.json'),'w'),ensure_ascii=False,indent=1)
for o in out: print(o)
