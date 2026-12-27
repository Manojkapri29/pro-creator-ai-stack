// Local Ollama HTTP client (zero dependencies, Node.js 18+).

export function createOllamaClient(config = {}) {
  const baseUrl = (config.baseUrl || process.env.OLLAMA_URL || "http://127.0.0.1:11434").replace(/\/+$/, "");
  const defaultModel = config.defaultModel ?? process.env.OLLAMA_MODEL ?? "";
  const fetchImpl = config.fetchImpl || globalThis.fetch;

  async function request(path, body) {
    let res;
    try {
      res = await fetchImpl(
        baseUrl + path,
        body
          ? { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) }
          : undefined,
      );
    } catch (e) {
      throw new Error(
        `Cannot reach Ollama at ${baseUrl}. Is the Ollama app running on the laptop? (${e.cause?.code || e.message})`,
      );
    }
    if (!res.ok) {
      throw new Error(`Ollama returned ${res.status}: ${(await res.text()).slice(0, 500)}`);
    }
    return res.json();
  }

  async function listModels() {
    return (await request("/api/tags")).models || [];
  }

  async function pickModel(requested) {
    if (requested || defaultModel) return requested || defaultModel;
    const usable = (await listModels()).filter((m) => !/embed/i.test(m.name));
    if (!usable.length) {
      throw new Error("No chat model is installed in Ollama. Install one with: ollama pull llama3.2");
    }
    return usable[0].name;
  }

  async function ask({ prompt, system, model, think, options } = {}) {
    if (typeof prompt !== "string" || !prompt.trim()) {
      throw new Error('"prompt" must be a non-empty string');
    }
    const chosen = await pickModel(model);
    const messages = [];
    if (system) messages.push({ role: "system", content: String(system) });
    messages.push({ role: "user", content: prompt });
    const payload = {
      model: chosen,
      messages,
      stream: false,
      ...(options && { options }),
      ...(typeof think === "boolean" && { think }),
    };
    const out = await request("/api/chat", payload);
    return { model: out.model || chosen, content: out.message?.content ?? "" };
  }

  return { listModels, pickModel, ask };
}
