---
version: "1.0"
generated: "2026-12-03"
---

# class_labels: from "can" to "soda can · CN1"

The robot publishes a detector's label, such as `can`. People should read "soda can". `dome_semantic` owns that mapping, in `class_profiles.yaml`, and this module finds the file and re-keys it.

## Finding the file

`default_profile_path` asks the ament index for the installed `dome_semantic` and returns `""` when the package or file is missing. The bridge then warns and shows raw labels. **Labels are a nicety**, so a missing file must not stop the map.

## Re-keying it

```python
by_canonical = load_class_profiles(path)
label_map = build_label_map(by_canonical)
return {label: by_canonical[canonical] for label, canonical in label_map.items()}
```

This is a *join*. Profiles are keyed by canonical class ("soda can"), messages carry detector labels ("can"), and each profile lists its labels. Several labels may point to one profile.

## Observations

- **A moved file once dropped every label without an error.** A test now checks the real installed file and is never skipped.
- **Profiles are read once, at startup**, so editing the yaml needs a viewer restart.
- **A wrong `class_profile_path` parameter raises** at launch, unlike a missing default. Someone who names a file wants that file.
