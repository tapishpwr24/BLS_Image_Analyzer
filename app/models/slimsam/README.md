# SlimSAM leaf finder

Quantized ONNX export of SlimSAM-77 (a compressed Segment Anything model), from
https://huggingface.co/Xenova/slimsam-77-uniform. Licence: Apache-2.0.

- `vision_encoder_strips.onnx`: runs once per photo (about 2–6 s on a phone). This is the upstream
  `vision_encoder_quantized.onnx` with its four global-attention layers rewritten to work in 16 strips
  of query rows, one after another (`tools/strip_attention.py`). The output is identical (max difference 0.0),
  but peak memory drops from about 1.5 GB to about 0.6 GB, which keeps iPhones from restarting the app.
- `prompt_encoder_mask_decoder_quantized.onnx`: runs for each tap (well under a second)

Bundled with the app so it works offline and doesn't depend on Hugging Face being reachable.
Upstream: Chen et al., "SlimSAM: 0.1% Data Makes Segment Anything Slim" (2023);
Kirillov et al., "Segment Anything" (Meta AI, 2023).
