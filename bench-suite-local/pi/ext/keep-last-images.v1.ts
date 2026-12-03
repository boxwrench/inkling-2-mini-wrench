// pi extension (T36): the Loom server rejects any chat request with more than 4 images
// ("chat request supports at most 4 image occurrences", HTTP 400), and pi keeps every image it has
// read in the history, so a vision session dies on its 5th image. Before each model call, keep the
// last KEEP images and replace older ones with a short text note. The session file is not changed.
import type { ExtensionAPI } from "@earendil-works/pi-coding-agent";

const KEEP = Number(process.env.PI_KEEP_IMAGES ?? 3);

export default function (pi: ExtensionAPI) {
  pi.on("context", async (event) => {
    const messages: any[] = event.messages;
    const slots: Array<[any[], number]> = [];
    for (const m of messages) {
      if (Array.isArray(m?.content)) {
        m.content.forEach((b: any, i: number) => { if (b?.type === "image") slots.push([m.content, i]); });
      }
    }
    const drop = slots.length - KEEP;
    if (drop <= 0) return;
    for (let k = 0; k < drop; k++) {
      const [arr, i] = slots[k];
      arr[i] = { type: "text", text: "[an earlier image was omitted to stay under the server's 4-image limit]" };
    }
    return { messages };
  });
}
