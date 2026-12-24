"""Two-pass linear loudnorm to a 48 kHz / 24-bit WAV. loudnorm_two_pass.py <in.wav> <out.wav> [I=-15.0] [TP=-1.2]"""
import json, subprocess, sys
src, dst = sys.argv[1:3]
I = float(sys.argv[3]) if len(sys.argv) > 3 else -15.0
TP = float(sys.argv[4]) if len(sys.argv) > 4 else -1.2
base = f"loudnorm=I={I}:TP={TP}:LRA=9"

def measure(path, extra=""):
    p = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", path, "-af", f"{base}{extra}:print_format=json", "-f", "null", "-"],
                       capture_output=True, text=True, check=True).stderr
    return json.loads(p[p.rindex("{"):p.rindex("}") + 1])

m = measure(src)
par = (f":measured_I={m['input_i']}:measured_TP={m['input_tp']}:measured_LRA={m['input_lra']}"
       f":measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true")
mode = measure(src, par)["normalization_type"]
if mode != "linear":
    sys.exit("loudnorm fell back to dynamic mode, which pumps up the noise floor. Limit the peaks first, then rerun.")
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", src, "-af", f"{base}{par},aresample=48000", "-ar", "48000", "-c:a", "pcm_s24le", dst], check=True)
f = measure(dst)
print(f"{mode} | {f['input_i']} LUFS | {f['input_tp']} dBTP")
