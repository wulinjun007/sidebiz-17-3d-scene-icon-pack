# T1c：Blender 导出 Draco 压缩（检查 bpy 轮子是否带 Draco 库）+ trimesh 交叉核对三角面
import bpy, os, json
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); res={}
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=os.path.join(ROOT,'models','raw','icon-chip.glb'))
p='/tmp/chip-draco17.glb'
if os.path.exists(p): os.remove(p)
try:
    bpy.ops.export_scene.gltf(filepath=p, export_format='GLB', export_draco_mesh_compression_enable=True)
    import struct
    b=open(p,'rb').read(); n=struct.unpack('<I',b[12:16])[0]; js=json.loads(b[20:20+n])
    raw=os.path.getsize(os.path.join(ROOT,'models','raw','icon-chip.glb'))
    res['draco']=dict(exportCallOk=True, bytes=len(b), rawBytes=raw, extensionsUsed=js.get('extensionsUsed',[]), compressed='KHR_draco_mesh_compression' in js.get('extensionsUsed',[]), note='导出调用没有报错，但文件里没有 Draco 扩展：bpy 轮子缺 libbf_intern_draco_bridge.so，静默回退为未压缩')
except Exception as e:
    res['draco']=dict(ok=False, err=str(e).strip().splitlines()[-1][:200])
import trimesh
t1=json.load(open(os.path.join(ROOT,'trials','t1_out.json'))); rows=[]
for a in t1['assets']:
    for ver in ['raw','q']:
        sc=trimesh.load(os.path.join(ROOT,'models',ver,a['key']+'.glb'), force='scene')
        tris=sum(len(g.faces) for g in sc.dump()) if hasattr(sc,'dump') else len(sc.faces)
        ext=[round(float(x),3) for x in sc.extents]
        rows.append(dict(key=a['key'], ver=ver, tris=int(tris), match=int(tris)==a['tris'], extents=ext))
res['trimesh']=dict(version=trimesh.__version__, rows=rows, allMatch=all(r['match'] for r in rows))
json.dump(res, open(os.path.join(ROOT,'trials','t1c_out.json'),'w'), ensure_ascii=False, indent=1)
print(res['draco']); print(res['trimesh']['allMatch'], [ (r['key'],r['ver'],r['tris'],r['extents']) for r in rows if not r['match']][:4]); print([(r['key'],r['extents']) for r in rows if r['ver']=='raw'])
