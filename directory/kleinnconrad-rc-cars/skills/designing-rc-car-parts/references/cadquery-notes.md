# CadQuery notes

Problems that cost time in the T410R project, and what worked.

- **Cuts and unions:** let tools stick out. Cut a hole with a cylinder that starts 1 mm below the plate and ends 1 mm
  above it. Two solids that share exactly the same face can fuse into a broken solid, and the next operations fail
  without an error.
- **Check after each big step:** `solid.isValid()`, exactly one solid, and a volume that is plausible. A failed boolean
  often returns the unchanged part or an empty one instead of raising.
- **Chamfers and fillets last**, and not on `edges()` of the whole part. Select the edges, start with the radii in inner
  corners, then chamfer outer edges. If a group fails, do it edge by edge with a smaller size and list the edges that
  stayed sharp. 0.3 mm chamfer and 0.5 mm radius suit printed 1:10 parts.
- **Kernel hangs or crashes:** some edge layouts make the kernel hang. Run risky operations in a child process with a
  time limit. Use `multiprocessing` with the `spawn` start method: `os.fork` does not exist on Windows.
- **Features closer than approx. 0.8 mm** to each other leave no room for a chamfer. Move one of them.
- **Keep functional faces out of the edge treatment:** bearing seats, contact faces, thread entries.
- **Export and read back:** write the STEP file, import it again and report the volume and size of the imported solid.
  This describes the file the supplier gets.
- **STL tolerance:** `tolerance=0.01, angularTolerance=0.1` is fine enough for 1:10 parts.
- **Names in an assembly:** give every part a name in the `cq.Assembly`. The overlap check can then report by name.
- **Version control:** STEP files contain a time stamp, so each run changes the file. Commit an exported file only when
  its geometry changed (compare volume, size and hole list).
- **Symmetry:** mirror the part and intersect both. If the volume of the difference is not zero, left and right need
  separate files.
- **Run time:** an overlap check of 200 parts takes seconds if the bounding boxes are compared first, and many minutes
  without.
