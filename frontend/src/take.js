/* In seconds. The analyzer needs PITCH of clear pitch, and SHORTEST leaves room for pauses */
export const PITCH = 5, SHORTEST = 10, LONGEST = 5 * 60;

/* Records until stopped, until just before LONGEST, or until the microphone goes away.
   `onEnd` receives the sound and its length. It is never called for a dropped take,
   which closes the microphone even when it was still opening. */
export function record({ onStart, onEnd, onError }) {
  let recorder, dropped = false;
  const stop = () => {
    if (recorder?.state === 'recording') recorder.stop();
  };

  const open = async () => {
    const stream = await navigator.mediaDevices.getUserMedia({
      audio: { echoCancellation: false, autoGainControl: false, noiseSuppression: false },
    });
    let context;
    const close = () => {
      stream.getTracks().forEach(track => track.stop());
      context?.close();
    };
    if (dropped) return close();
    try {
      context = new AudioContext();
      const analyser = context.createAnalyser();
      context.createMediaStreamSource(stream).connect(analyser);

      const chunks = [], start = Date.now();
      recorder = new MediaRecorder(stream);
      recorder.ondataavailable = ({ data }) => chunks.push(data);
      recorder.onstop = () => {
        close();
        if (!dropped) onEnd(new Blob(chunks), (Date.now() - start) / 1000);
      };
      recorder.start();
      setTimeout(stop, (LONGEST - 1) * 1000); // a take above LONGEST would be refused
      onStart(analyser);
    } catch (error) {
      close();
      throw error;
    }
  };
  open().catch(error => dropped || onError(error));

  return {
    stop,
    drop() {
      dropped = true;
      stop();
    },
  };
}
