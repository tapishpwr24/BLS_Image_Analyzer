# Usage: python tools/strip_attention.py vision_encoder_quantized.onnx vision_encoder_strips.onnx 16
# Split SAM global attention into query-row strips run one after another (same maths, far less memory).
import onnx, sys
from onnx import helper as h, TensorProto as T, numpy_helper as nh
import numpy as np
src, dst, K = sys.argv[1], sys.argv[2], int(sys.argv[3])
m = onnx.load(src); g = m.graph
G, R = 64, 64 // K                      # grid 64x64, query rows per strip
inits = []
def c(name, arr): inits.append(nh.from_array(np.array(arr, dtype=np.int64), name)); return name
new_nodes = {}; drop = set()
for L in (2, 5, 8, 11):
    p = f"/vision_encoder/layers.{L}/attn/"; q = f"/chunk{L}/"
    Q, KT, V = p+"Mul_2_output_0", p+"Transpose_1_output_0", p+"Squeeze_2_output_0"
    RH, RW = p+"Unsqueeze_17_output_0", p+"Unsqueeze_18_output_0"
    OUT = p+"MatMul_1_output_0"
    drop |= {p+n for n in ["MatMul","Reshape_5","Add_2","Add_3","Reshape_6","Softmax","Cast_14","Cast_15","MatMul_1"]}
    nodes = []; outs = []; prev = None
    s5 = c(q+"s5", [0, R, G, G, G]); s3 = c(q+"s3", [0, R*G, G*G]); ax1 = c(q+"ax1", [1])
    for k in range(K):
        t = f"{q}{k}_"
        if prev is None:
            st, sr = c(t+"st", [k*R*G]), c(t+"sr", [k*R])
        else:   # depend on the previous strip so strips run strictly one at a time
            nodes += [h.make_node("Shape", [prev], [t+"shp3"]),
                      h.make_node("Slice", [t+"shp3", c(t+"z0", [0]), c(t+"z1", [1])], [t+"shp"]),
                      h.make_node("Mul", [t+"shp", c(t+"z", [0])], [t+"zz"]),
                      h.make_node("Add", [t+"zz", c(t+"st0", [k*R*G])], [t+"st"]),
                      h.make_node("Add", [t+"zz", c(t+"sr0", [k*R])], [t+"sr"])]
            st, sr = t+"st", t+"sr"
        en, er = t+"en", t+"er"
        nodes += [h.make_node("Add", [st, c(t+"dq", [R*G])], [en]), h.make_node("Add", [sr, c(t+"dr", [R])], [er]),
                  h.make_node("Slice", [Q, st, en, ax1], [t+"q"]),
                  h.make_node("MatMul", [t+"q", KT], [t+"s"]),
                  h.make_node("Reshape", [t+"s", s5], [t+"s5"]),
                  h.make_node("Slice", [RH, sr, er, ax1], [t+"rh"]),
                  h.make_node("Slice", [RW, sr, er, ax1], [t+"rw"]),
                  h.make_node("Add", [t+"s5", t+"rh"], [t+"a"]),
                  h.make_node("Add", [t+"a", t+"rw"], [t+"b"]),
                  h.make_node("Reshape", [t+"b", s3], [t+"b3"]),
                  h.make_node("Softmax", [t+"b3"], [t+"sm"], axis=-1),
                  h.make_node("MatMul", [t+"sm", V], [t+"o"])]
        outs.append(t+"o"); prev = t+"o"
    nodes.append(h.make_node("Concat", outs, [OUT], axis=1))
    new_nodes[p+"MatMul_1"] = nodes
out = []
for n in g.node:
    if n.name in new_nodes: out += new_nodes[n.name]
    elif n.name not in drop: out.append(n)
del g.node[:]; g.node.extend(out); g.initializer.extend(inits)
onnx.checker.check_model(m); onnx.save(m, dst); print("ok", len(g.node))
