export async function openCamera(videoEl: HTMLVideoElement) {
    const stream = await navigator.mediaDevices.getUserMedia({
      video: { facingMode: "environment" }, audio: false
    });
    videoEl.srcObject = stream;
    await videoEl.play();
    return stream;
  }
  export function stopCamera(stream?: MediaStream | null) {
    stream?.getTracks().forEach(t => t.stop());
  }
  export async function snapshot(videoEl: HTMLVideoElement, maxW = 1280, quality = 0.9) {
    const canvas = document.createElement("canvas");
    const ratio = videoEl.videoWidth / videoEl.videoHeight || (16/9);
    canvas.width = maxW;
    canvas.height = Math.round(maxW / ratio);
    const ctx = canvas.getContext("2d")!;
    ctx.drawImage(videoEl, 0, 0, canvas.width, canvas.height);
    return new Promise<Blob>((resolve) =>
      canvas.toBlob((b) => resolve(b!), "image/jpeg", quality)
    );
  }
  