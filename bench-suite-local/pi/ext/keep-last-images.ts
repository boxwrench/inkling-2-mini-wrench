// pi extension (T36, v3 "show once"). Two Loom server facts, both measured on bl_t3 + vision (T36):
//  1. a chat request may contain at most 4 images (HTTP 400 otherwise);
//  2. a request with ANY image in it gets no prefix-cache reuse (cached stayed at 2,048 tokens = the system
//     prompt, uncached input was 35-80K per step), so every step after the first image re-read the whole prompt:
//     5.8M prefill tokens for 55K decoded, and 40 of 56 minutes of server time.
// So an image is kept only in the model call that has not seen it yet (its message comes after the last
// assistant message); in every later call it becomes a short text note. Later calls are then image-free
// and share the cached prefix; the model's own description of the image stays in its text. At most 4 fresh
// images are sent in one call. The session file is not changed.
import type { ExtensionAPI } from "@earendil-works/pi-coding-agent";

const MAX_FRESH = 4;
const NOTE = "[image shown once and omitted afterwards; see the notes above]";

export default function (pi: ExtensionAPI) {
  pi.on("context", async (event) => {
    const messages: any[] = event.messages;
    let lastAssistant = -1;
    messages.forEach((m, i) => { if (m?.role === "assistant") lastAssistant = i; });
    const fresh: Array<[any[], number]> = [];
    let changed = false;
    messages.forEach((m, i) => {
      if (!Array.isArray(m?.content)) return;
      m.content.forEach((b: any, j: number) => {
        if (b?.type !== "image") return;
        if (i > lastAssistant) fresh.push([m.content, j]);
        else { m.content[j] = { type: "text", text: NOTE }; changed = true; }
      });
    });
    for (let k = 0; k < fresh.length - MAX_FRESH; k++) {  // more than 4 fresh: keep the newest 4
      const [arr, j] = fresh[k]; arr[j] = { type: "text", text: NOTE }; changed = true;
    }
    return changed ? { messages } : undefined;
  });
}
