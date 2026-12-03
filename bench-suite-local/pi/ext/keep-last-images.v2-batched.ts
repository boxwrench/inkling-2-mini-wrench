// pi extension (T36, v2 batched): the Loom server rejects any chat request with more than 4 images
// ("chat request supports at most 4 image occurrences", HTTP 400), and pi keeps every image it has read.
// v1 replaced the oldest image on every new image, which rewrote the start of the history each turn and
// defeated the server's prefix cache (bl_t3 + vision: 5.8M prefill tokens for 55K decoded, 107:1).
// v2 allows up to 4 images, and when a 5th arrives collapses older ones in ONE step, then leaves the
// history untouched until the next collapse: with N images in the session the kept count is
// N (N<=4), else 2 + ((N-5) mod 3). So the prefix changes once per 3 new images, not once per image.
// The decision depends only on N, so it is identical on every call between collapses. The session file is
// not changed.
import type { ExtensionAPI } from "@earendil-works/pi-coding-agent";

export function keptCount(n: number): number {
  return n <= 4 ? n : 2 + ((n - 5) % 3);
}

export default function (pi: ExtensionAPI) {
  pi.on("context", async (event) => {
    const messages: any[] = event.messages;
    const slots: Array<[any[], number]> = [];
    for (const m of messages) {
      if (Array.isArray(m?.content)) {
        m.content.forEach((b: any, i: number) => { if (b?.type === "image") slots.push([m.content, i]); });
      }
    }
    const drop = slots.length - keptCount(slots.length);
    if (drop <= 0) return;
    for (let k = 0; k < drop; k++) {
      const [arr, i] = slots[k];
      arr[i] = { type: "text", text: "[an earlier image was omitted to stay under the server's 4-image limit]" };
    }
    return { messages };
  });
}
