#!/bin/bash
# Make a Chrome wrapper that uses the T4 for WebGL (default headless Chrome falls back to CPU). Then: export CHROME=/tmp/gpu/chrome
B=${1:-$(find /tmp/ms-playwright -path '*chrome-linux64/chrome' -type f 2>/dev/null | head -1)}
[ -x "$B" ] || { echo "Chromium not found; pass its path"; exit 1; }
mkdir -p /tmp/gpu
echo '{"file_format_version":"1.0.0","ICD":{"library_path":"/usr/lib64-nvidia/libEGL_nvidia.so.0"}}' > /tmp/gpu/egl.json
cat > /tmp/gpu/chrome <<W
#!/bin/bash
export LD_LIBRARY_PATH=/usr/lib64-nvidia __EGL_VENDOR_LIBRARY_FILENAMES=/tmp/gpu/egl.json
exec "$B" --no-sandbox --disable-gpu-sandbox --ignore-gpu-blocklist --enable-gpu --use-gl=angle --use-angle=gl-egl "\$@"
W
chmod +x /tmp/gpu/chrome; echo /tmp/gpu/chrome
