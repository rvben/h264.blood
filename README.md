# h264

Decode H.264 video into Y, Cb and Cr planes in [Blood](https://blood-lang.org).
The decoder runs in memory with no package dependencies, native libraries or system capabilities.
It handles progressive 8-bit 4:2:0 video, including I, P and B pictures, CABAC,
CAVLC, multiple slices and weighted prediction.

## Install

```sh
blood pkg add github:rvben/h264.blood@v0.1.1 --name h264
```

This repository uses Blood 0.0.23. Blood is pre-alpha.

## Decode a picture

Keep one decoder per stream. Pass one complete access unit at a time in decoding
order. Prefix every NAL unit with its length as four big-endian bytes. The
length counts the NAL header and payload, excluding the prefix itself.

```blood
let decoder = h264.Decoder.new()
if decoder.decode(picture)? {
    let width = decoder.width()
    let height = decoder.height()
    let first_row = decoder.y()[0..width]
    std.sys.Stdio.write_out("${width}x${height} first luma sample ${first_row[0]}\n")?
}
```

Here `picture` is a byte slice. The enclosing function propagates `h264.Error`
and `std.sys.IoError` and provides `std.sys.Stdio`. Run `make example` to
decode [a complete red picture](example/main.blood). Its first samples are
`Y=81 Cb=90 Cr=240`.

- **Parameter sets.** Supply the SPS and PPS in the stream or call
  `decoder.configure(sps, pps)?` with two NAL units including their header
  bytes and without lengths or start codes.
- **Output.** Only read a picture when `decode` returns true. A false result
  can mean the input contained only parameter sets or the decoder is waiting
  for a recovery point. Read or copy the planes before mutating the decoder.
- **Rows.** `width()` and `height()` give visible luma dimensions. Row `r`
  starts at `r * y_stride()` in `y()` and at `r * chroma_stride()` in
  `u()` and `v()`. Each chroma plane has half the width and height, rounded
  up. Rows can have padding.
- **Order.** Pictures arrive in decoding order. Use `order_count()` to reorder
  for display. `starts_sequence()` marks a boundary before which earlier
  pictures must be shown.
- **Recovery.** Handle `Damaged` and `Unsupported` errors. After a decode
  error, continue at an IDR picture or recovery point. `reset()` discards
  pictures and keeps parameter sets. Use a fresh decoder for a new stream.

`set_skip_non_reference(true)` skips pictures that other pictures do not need.
`set_skip_deblocking(true)` trades accuracy for speed. Differences can propagate
through reference pictures until the next IDR.

## Using Annex B or a hardware decoder

[bitstream.blood](https://github.com/rvben/bitstream.blood) reads headers and
reference lists for hardware decoding of H.264 and H.265. When you need pixels
in software, feed this decoder H.264 access units directly.

For Annex B input, first obtain one access unit from your demuxer. Call
`bitstream.units` on it to locate the NAL units. For each range, write its size
as four big-endian bytes followed by its bytes. Pass the resulting buffer to
`decode` once for the whole picture. This also handles B pictures because the
splitter only reads start codes. The hardware header reader has a narrower
feature set and need not run first.

## Scope

The coded picture limit is 4096 by 2304. The decoder does not support
interlacing, MBAFF, slice groups, data partitioning, SP/SI slices, higher
bit depths or other chroma formats. The caller handles container parsing,
timestamps, display order and colour conversion.

## Checks

| Command | Coverage |
| --- | --- |
| `make check` | Type checking, lint, pixel comparisons, error recovery, damaged inputs and a runnable example |
| `make reference` | Recompute the expected pixel hashes for 206 pictures in 12 clips with FFmpeg, ffprobe and Python 3.10+ |
| `make outside` | Build and run the example from an empty package cache using the local Git commit |
| `make installed` | Install the published tag in a fresh project and verify its commit and output |

Set `BLOOD` to the compiler path if `blood` is outside your search path.
Only the optional reference check uses FFmpeg.

## Try another compiler

From the repository root, run the checks and [example](example/main.blood)
with a specific Blood executable. Use an absolute path to the unpacked compiler.

```sh
make compat BLOOD=/path/to/blood
```

The target prints the compiler version, ignores workspace toolchain pins for this
run and reruns the tests without cached verdicts.

## Related Blood libraries

- [bitstream.blood](https://github.com/rvben/bitstream.blood) Read H.264 and H.265 picture headers for hardware decoding.
- [rtsp.blood](https://github.com/rvben/rtsp.blood) Negotiate camera streams and parse RTSP, SDP and RTP packets.
- [vision.blood](https://github.com/rvben/vision.blood) Prepare images for detection, measure motion and track objects.
- [onnx.blood](https://github.com/rvben/onnx.blood) Run float32 models with an installed copy of ONNX Runtime.
- [rtc.blood](https://github.com/rvben/rtc.blood) Send media over WebRTC with an experimental transport.
- [onvif.blood](https://github.com/rvben/onvif.blood) Discover cameras, request stream URLs and control pan, tilt and zoom.
- [mqtt.blood](https://github.com/rvben/mqtt.blood) Publish events and subscribe to commands over MQTT 3.1.1.

## License

[MIT](LICENSE). See [NOTICE](NOTICE) for the BSD-2-Clause attribution
for tables derived in part from OpenH264. This package contains source code
and test clips. It does not ship Cisco's OpenH264 binary. Check the patent
licensing requirements for your intended use and distribution separately.
