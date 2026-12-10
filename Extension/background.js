chrome.runtime.onMessage.addListener((msg, sender, sendResponse) => {
  if (msg.type === "send_designs") {

    // Gauto serverio URL iš atminties arba naudojame numatytąjį localhost
    chrome.storage.local.get(["serverUrl"], (result) => {
      const serverUrl = result.serverUrl || "http://127.0.0.1:5000";
      const endpoint = msg.highGap ? "/api/add_designs/highgap" : "/api/add_designs";

      fetch(`${serverUrl}${endpoint}`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          designs: msg.designs,
          model: msg.model || null,
          jobName: msg.jobName || null,
          bidNumber: msg.bidNumber || null
        })
      })
      .then(async res => {
        const data = await res.json().catch(() => null);
        if (!res.ok) {
          if (data?.error) throw new Error(data.error);
          if (msg.highGap && res.status === 404) {
            throw new Error("Atnaujinkite Podbase Container Studio, kad galėtumėte siųsti į HighGap šabloną.");
          }
          throw new Error(`HTTP Error ${res.status}: ${res.statusText}`);
        }
        return data;
      })
      .then(data => {
        if (data && data.success) {
          sendResponse({ ok: true, model: data.model });
        } else {
          sendResponse({ ok: false, error: `Server response error: ${data?.error || 'Unknown error'} (URL: ${serverUrl})` });
        }
      })
      .catch(err => {
        sendResponse({ ok: false, error: `${err.toString()} (URL: ${serverUrl}${endpoint})` });
      });
    });

    return true; // keep channel open for async sendResponse
  }
});
