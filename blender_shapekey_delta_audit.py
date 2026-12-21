"""Audit one relative Blender shape key against a named vertex region."""
import argparse
import json
import math
import sys
import bpy

MARK = "BLENDER_SHAPEKEY_DELTA_AUDIT "

def inspect(scene, name, key_name, parent_name, allowed_name, epsilon=1e-6, min_changed=1):
    obj = scene.objects.get(name)
    if obj is None or obj.type != "MESH":
        raise ValueError("expected a named scene mesh")
    mesh = obj.data
    keys = mesh.shape_keys
    if keys is None or not keys.use_relative:
        raise ValueError("only meshes with relative shape keys are supported")
    key = keys.key_blocks.get(key_name)
    if key is None or key == keys.reference_key:
        raise ValueError("expected an existing non-reference shape key")
    expected_parent = keys.key_blocks.get(parent_name)
    actual_parent = key.relative_key
    if expected_parent is None or expected_parent == key:
        raise ValueError("expected an existing distinct relative key")
    if actual_parent is None or actual_parent == key:
        raise ValueError("shape key lacks a distinct actual relative key")
    allowed = obj.vertex_groups.get(allowed_name)
    if allowed is None:
        raise ValueError("expected an existing allowed vertex group on this object")
    count = len(mesh.vertices)
    if not count or count != len(key.data) or count != len(actual_parent.data):
        raise ValueError("shape key and mesh vertex counts differ or are empty")
    allowed_set = {v.index for v in mesh.vertices if any(
        g.group == allowed.index and g.weight > 0 for g in v.groups
    )}
    if not allowed_set:
        raise ValueError("allowed vertex group has no positively weighted vertices")

    inside = outside = 0
    max_delta = max_outside = 0.0
    samples = []
    for i,(vertex,parent_vertex) in enumerate(zip(key.data,actual_parent.data)):
        delta = math.dist(vertex.co,parent_vertex.co)
        if not math.isfinite(delta):
            raise ValueError("shape key contains non-finite vertex data")
        max_delta = max(max_delta,delta)
        if delta <= epsilon:
            continue
        if i in allowed_set:
            inside += 1
        else:
            outside += 1
            max_outside = max(max_outside,delta)
            if len(samples)<100:
                samples.append(i)

    parent_matches = actual_parent == expected_parent
    runtime_mask = key.vertex_group or None
    return {
        "pass": parent_matches and outside == 0 and inside >= min_changed,
        "object": obj.name, "shape_key": key.name,
        "expected_relative_key": expected_parent.name,
        "actual_relative_key": actual_parent.name, "relative_key_matches": parent_matches,
        "allow_group": allowed.name, "allow_group_vertex_count": len(allowed_set),
        "vertex_count": count, "delta_epsilon": epsilon, "min_changed_inside": min_changed,
        "changed_inside": inside, "changed_outside": outside,
        "outside_indices_first_100": samples, "max_delta": max_delta, "max_outside_delta": max_outside,
        "runtime_key_mask": runtime_mask, "runtime_key_muted": key.mute,
        "runtime_slider_value": key.value,
    }

def main(argv):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--object",required=True)
    p.add_argument("--key",required=True)
    p.add_argument("--relative-to",required=True)
    p.add_argument("--allow-group",required=True)
    p.add_argument("--epsilon",type=float,default=1e-6)
    p.add_argument("--min-changed",type=int,default=1)
    args=p.parse_args(argv)
    if not bpy.data.filepath:
        p.error("open a .blend file first")
    if not math.isfinite(args.epsilon) or args.epsilon < 0 or args.min_changed < 1:
        p.error("epsilon must be finite and nonnegative; min-changed must be positive")
    try:
        report=inspect(bpy.context.scene,args.object,args.key,args.relative_to,
                       args.allow_group,args.epsilon,args.min_changed)
    except ValueError as exc:
        p.error(str(exc))
    print(MARK+json.dumps(report,sort_keys=True,allow_nan=False),flush=True)
    return int(not report["pass"])

if __name__ == "__main__":
    raise SystemExit(main(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []))
