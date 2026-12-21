# Blender Shape Key Delta Audit

Check whether a named expression key contains movement outside its approved
vertex group, points to the wrong relative key, or fails to move enough
vertices inside the group. This can catch raw data a viewport mask hides.

    blender -b --factory-startup --disable-autoexec face.blend --python-exit-code 3 --python blender_shapekey_delta_audit.py -- --object Face --key MouthOpen --relative-to JawBase --allow-group Mouth
    python3 -B -m unittest discover -s tests -v

Use an independently selected positive-weight vertex group as the policy.
The audit compares each stored position to the key's **actual** relative
parent, in object-local units. It independently reports whether that parent
is the one you expected. Movement is Euclidean: pass `--epsilon` to set the
minimum distance counted as movement (default 0.000001) and `--min-changed`
to require a number of in-group moved vertices (default 1). Up to the first
100 offending vertex indices are reported; counts are not clipped.

The report is one JSON line after `BLENDER_SHAPEKEY_DELTA_AUDIT`, among
Blender's logs. Exit 0 passes, 1 is an audit mismatch, 2 is invalid input
and 3 is a Blender script exception. Confirm the JSON line too.
Tested with Blender 4.3.2. The audit script never saves or changes data;
tests generate their own original .blend fixture and verify its SHA stays
unchanged after each audit.

Scope: one mesh, a relative non-basis key, no modifiers, vertex reindexing,
rigging, rendered output, or exporter behavior. Runtime slider, mute and
key-specific vertex group are reported but deliberately not applied to the
stored deltas: a Blender viewport can conceal data that a later pipeline
may use differently. This tool is not a fix, renderer or evaluation of
runtime deformation.
