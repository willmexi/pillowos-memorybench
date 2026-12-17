// PillowOS as a memorybench provider. Copy to src/providers/pillow/index.ts in a memorybench checkout (see
// README.md). It talks to a PillowOS endpoint, or to server/fullhistory.py for the control, at PILLOW_URL.
import type { Provider, ProviderConfig, IngestOptions, IngestResult, SearchOptions } from "../../types/provider"
import type { UnifiedSession } from "../../types/unified"

export class PillowProvider implements Provider {
  name = "pillow"
  concurrency = { default: 8 }
  // The reader sees what our own LoCoMo runner shows it: PillowOS's dated passages and memories, in rank order.
  prompts = { formatContext: (rs: unknown) => (rs as { content: string }[]).map((r) => r.content).join("\n\n") }
  private url = "http://127.0.0.1:8090"

  async initialize(c: ProviderConfig) {
    this.url = String(c.baseUrl || process.env.PILLOW_URL || this.url).replace(/\/$/, "")
  }

  private async post(path: string, body: unknown): Promise<any> {
    for (let attempt = 1; ; attempt++) {
      const r = await fetch(this.url + path, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) })
      if (r.ok) return r.json()
      if (attempt >= 3) throw new Error(`PillowOS ${path} ${r.status}: ${(await r.text()).slice(0, 300)}`)
      await new Promise((ok) => setTimeout(ok, 2000 * attempt))
    }
  }

  async ingest(sessions: UnifiedSession[], o: IngestOptions): Promise<IngestResult> {
    for (const s of sessions) {
      await this.post("/add", {
        user_id: o.containerTag,
        session_id: s.sessionId,
        date: (s.metadata?.date as string) ?? null,
        messages: s.messages.map((m) => ({ role: m.role, content: m.content, speaker: m.speaker, timestamp: m.timestamp })),
      })
    }
    return { documentIds: sessions.map((s) => s.sessionId) }
  }

  async awaitIndexing(_r: IngestResult, tag: string) {
    await this.post("/sleep", { user_id: tag })
  }

  async search(q: string, o: SearchOptions): Promise<unknown[]> {
    // PillowOS's context is bounded by its own token budget (recorded in the run notes), not by `limit`.
    return (await this.post("/search", { user_id: o.containerTag, query: q, top_k: 100 })).data
  }

  async clear(tag: string) {
    await this.post("/forget", { user_id: tag })
  }
}
