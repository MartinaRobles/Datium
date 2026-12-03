
const messages = document.getElementById("messages");
const form = document.getElementById("chat-form");
const input = document.getElementById("message-input");
const status = document.getElementById("status");
const sendButton = document.getElementById("send-button");

let sending = false;

function addMessage(text, role) {
  const bubble = document.createElement("div");
  bubble.className = "bubble " + role;

  // Nunca interpretamos respuestas como HTML.
  // Esto evita ejecutar etiquetas o scripts
  // incluidos en mensajes.
  bubble.textContent = text;

  messages.appendChild(bubble);
  messages.scrollTop = messages.scrollHeight;
}

async function sendMessage(text) {
  const message = text.trim();

  if (!message || sending || message.length > 2000) {
    return;
  }

  sending = true;
  sendButton.disabled = true;
  input.disabled = true;
  status.textContent = "AquaIA está respondiendo...";

  addMessage(message, "user");

  try {
    const response = await fetch("/web/chat", {
      method: "POST",
      credentials: "same-origin",
      headers: {
        "Content-Type": "application/json",
        "X-AquaIA-Web": "1"
      },
      body: JSON.stringify({ message })
    });

    const result = await response.json();

    if (!response.ok) {
      if (response.status === 401) {
        throw new Error(
          "La sesión expiró. Recarga la página."
        );
      }
      throw new Error(
        "No se pudo completar la consulta."
      );
    }

    addMessage(result.reply, "assistant");
    status.textContent = "";

  } catch (error) {
    addMessage(
      error.message || "Error de conexión.",
      "assistant"
    );
    status.textContent = "Consulta no completada.";

  } finally {
    sending = false;
    sendButton.disabled = false;
    input.disabled = false;
    input.focus();
  }
}

form.addEventListener("submit", (event) => {
  event.preventDefault();
  const text = input.value;
  input.value = "";
  sendMessage(text);
});

document.querySelectorAll("[data-question]")
  .forEach((button) => {
    button.addEventListener("click", () => {
      sendMessage(button.dataset.question);
    });
  });
