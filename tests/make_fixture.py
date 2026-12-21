import bpy
import sys

def make():
    mesh=bpy.data.meshes.new("FaceMesh")
    mesh.from_pydata([(0,0,0),(1,0,0),(1,1,0),(0,1,0)],[],[(0,1,2,3)])
    obj=bpy.data.objects.new("Face",mesh)
    bpy.context.scene.collection.objects.link(obj)
    group=obj.vertex_groups.new(name="Mouth")
    group.add([0,1],1.0,"REPLACE")
    group.add([2],0.0,"REPLACE")
    basis=obj.shape_key_add(name="Basis",from_mix=False)
    parent=obj.shape_key_add(name="JawBase",from_mix=False)
    parent.data[3].co.z=.5
    for name in ("MouthOpen","MaskedLeak","NoDelta","TinyLeak"):
        key=obj.shape_key_add(name=name,from_mix=False)
        key.relative_key=parent
        for i in range(4):
            key.data[i].co=parent.data[i].co
        if name!="NoDelta":
            key.data[0].co.z=.25
        if name=="MaskedLeak":
            key.data[2].co.z=.75
            key.vertex_group="Mouth"
            key.mute=True
        if name=="TinyLeak":
            key.data[2].co.z=.00001
    return bpy.context.scene

if __name__=="__main__":
    make()
    bpy.ops.wm.save_as_mainfile(filepath=sys.argv[sys.argv.index("--")+1])
