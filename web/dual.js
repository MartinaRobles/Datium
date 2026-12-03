
const messages = document.getElementById("messages");
const input = document.getElementById("dual-input");
const form = document.getElementById("dual-form");
const send = document.getElementById("dual-send");
const status = document.getElementById("dual-status");
const description = document.getElementById("mode-description");
const tools = document.getElementById("tool-events");

const offlineButton = document.getElementById("mode-offline");
const mockButton = document.getElementById("mode-mock");

let mode = "offline";
let busy = false;

// Historial visual separado por motor.
// El backend mantiene sus propios
// historiales independientes.
const histories = {
  offline: [],
  mock: []
};

const events = {
  offline: [],
  mock: []
};


function addBubble(text, role) {
  const bubble = document.createElement("div");
  bubble.className = "bubble " + role;

  // Nunca interpretamos datos como HTML.
  bubble.textContent = text;

  messages.appendChild(bubble);
  messages.scrollTop = messages.scrollHeight;
}


function render() {
  messages.replaceChildren();
  tools.replaceChildren();

  const history = histories[mode];

  if (history.length === 0) {
    addBubble(
      mode === "offline"
        ? "Soy AquaIA offline. 💧 Puedes consultar deuda, consumo y seguimiento ficticios."
        : "Soy el simulador SDK Mock. 🧪 Demuestro el protocolo de herramientas, no una IA real.",
      "assistant"
    );
  }

  for (const item of history) {
    addBubble(item.text, item.role);
  }

  for (const event of events[mode]) {
    const li = document.createElement("li");

    li.textContent =
      event.herramienta + " — " +
      event.resultado;

    tools.appendChild(li);
  }

  offlineButton.setAttribute(
    "aria-pressed",
    String(mode === "offline")
  );

  mockButton.setAttribute(
    "aria-pressed",
    String(mode === "mock")
  );

  description.textContent =
    mode === "offline"
      ? "Motor actual: respuestas estructuradas y memoria conversacional."
      : "SDK Mock: llamadas de herramientas simuladas. Sin razonamiento ni OpenAI real.";
}


function changeMode(next) {
  if (busy || !["offline", "mock"].includes(next)) {
    return;
  }

  mode = next;
  status.textContent = "";
  render();
}


async function sendMessage(text) {
  const message = text.trim();

  if (!message || busy || message.length > 2000) {
    return;
  }

  busy = true;
  input.disabled = true;
  send.disabled = true;

  const activeMode = mode;

  histories[activeMode].push({
    role: "user",
    text: message
  });

  render();
  status.textContent = "Procesando consulta...";

  try {
    const response = await fetch("/dual/chat", {
      method: "POST",
      credentials: "same-origin",
      headers: {
        "Content-Type": "application/json",
        "X-AquaIA-Dual": "1"
      },
      body: JSON.stringify({
        message,
        mode: activeMode
      })
    });

    const result = await response.json();

    if (!response.ok) {
      throw new Error(
        response.status === 401
          ? "La sesión expiró. Recarga la página."
          : "No se pudo procesar la consulta."
      );
    }

    histories[activeMode].push({
      role: "assistant",
      text: result.reply
    });

    events[activeMode].push(
      ...result.events
    );

    // Limitar datos visuales en memoria.
    histories[activeMode] =
      histories[activeMode].slice(-30);

    events[activeMode] =
      events[activeMode].slice(-20);

    status.textContent = "";

  } catch (error) {
    histories[activeMode].push({
      role: "assistant",
      text: error.message || "Error de conexión."
    });

    status.textContent = "Consulta no completada.";

  } finally {
    busy = false;
    input.disabled = false;
    send.disabled = false;
    render();
    input.focus();
  }
}


form.addEventListener("submit", event => {
  event.preventDefault();

  const message = input.value;
  input.value = "";

  sendMessage(message);
});


document.querySelectorAll("[data-question]")
  .forEach(button => {
    button.addEventListener("click", () => {
      sendMessage(button.dataset.question);
    });
  });


offlineButton.addEventListener("click", () => {
  changeMode("offline");
});

mockButton.addEventListener("click", () => {
  changeMode("mock");
});

render();
