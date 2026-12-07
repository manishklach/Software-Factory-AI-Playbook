// Each rendered view receives only the excerpts available to its simulated identity.
(() => {
  const panel = document.querySelector("#rag");
  const docs = JSON.parse(panel.querySelector("script").textContent);
  const answer = panel.querySelector("output");
  const mode = panel.querySelector("select");
  const ask = panel.querySelector("button");
  const local = panel.dataset.server === "true";
  if (!local) mode.querySelector('[value="server"]').remove();
  let generator;
  const empty = "No supported answer in the evidence available to this user.";
  const terms = text => new Set((text.toLowerCase().match(/[a-z0-9]+/g) || [])
    .filter(t => !["a","an","the","what","where","which","is","are","do","does","go","to","for","how","i","we"].includes(t)));
  ask.onclick = async () => {
    const question = panel.querySelector("input").value.trim();
    if (!question) { answer.textContent = "Enter a question."; return; }
    ask.disabled = true;

    try {
      let doc;
      if (!docs.length) { answer.textContent = empty; return; }
      if (mode.value === "offline" || mode.value === "browser") {
        const query = terms(question);
        const ranked = docs.map(d => ({d, hits:[...query].filter(t => terms(d.text).has(t)).length}))
          .sort((a,b) => b.hits-a.hits);
        if (ranked[0]?.hits) doc = ranked[0].d;
        if (doc && mode.value === "browser") {
          answer.textContent = "Loading FLAN-T5 Small. First use downloads the model; later visits can use its cache.";
          const {pipeline, env} = await import("https://cdn.jsdelivr.net/npm/@xenova/transformers@2.17.2/dist/transformers.min.js");
          env.allowLocalModels = false;
          env.backends.onnx.wasm.numThreads = 1;
          generator ??= await pipeline("text2text-generation", "Xenova/flan-t5-small", {
            revision: "311454e83bc784267fd7eef5940ee854144abbec",
            quantized: true
          });
          answer.textContent = "Reading the permitted passage…";
          const result = await generator("Read this passage and answer the question. Passage: " + doc.text + " Question: " + question,
            {max_new_tokens: 32, do_sample: false});
          const generated = result[0].generated_text.trim().replace(/[.!?]+$/, "");
          doc = generated && doc.text.toLowerCase().includes(generated.toLowerCase())
            ? {...doc, answer: generated} : undefined;
        }
      } else {
        answer.textContent = "Asking the server model…";
        const response = await fetch("ask", {method:"POST",headers:{"Content-Type":"application/json"},
          body:JSON.stringify({question, token:document.querySelector('[name=token]').value})});
        if (!response.ok) throw Error("Request unavailable. Reload this view or check the server’s model configuration.");
        doc = (await response.json()).source;
      }
      answer.textContent = doc ? (doc.answer ? doc.answer + " — Evidence: " : "") + doc.text + " [" + doc.id + " v" + doc.version + "]" : empty;
    } catch (err) { answer.textContent = err.message; }
    finally { ask.disabled = false; }
  };
  window.addEventListener("pageshow", () => { answer.textContent = ""; });
})();
