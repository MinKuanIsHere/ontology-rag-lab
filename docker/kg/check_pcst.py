"""Build-time check: pcst_fast must solve a tiny chain graph correctly.

pcst_fast 1.0.10 silently returns all-zero results under numpy 2.x (found 2026-12-19), so the
image pins numpy 1.26 and refuses to build if this check fails.
"""
import numpy as np
import pcst_fast

fn = pcst_fast.pcst if hasattr(pcst_fast, "pcst") else pcst_fast.pcst_fast
vertices, edges = fn(np.array([[0, 1], [1, 2], [2, 3], [3, 4]], dtype=np.int64),
                     np.array([5.0, 0.0, 0.0, 0.0, 5.0]), np.ones(4), -1, 1, "strong", 0)
assert sorted(vertices.tolist()) == [0, 1, 2, 3, 4] and sorted(edges.tolist()) == [0, 1, 2, 3], (vertices, edges)
print("pcst_fast OK with numpy", np.__version__)
