function getCurrentTime() {
    const now = new Date();
    let hours = now.getHours();
    const minutes = now.getMinutes().toString().padStart(2, '0');
    const ampm = hours >= 12 ? 'PM' : 'AM';
    hours = hours % 12 || 12;
    return `${hours}:${minutes} ${ampm}`;
}

async function sendMessage() {
    const input = document.getElementById("user-input");
    const chatBox = document.getElementById("chat-box");
    const userMessage = input.value.trim();
    if (!userMessage) return;

    // Display user message
    chatBox.innerHTML += `
        <div class='message user'>
            <b>You:</b> ${userMessage} <span class="time">${getCurrentTime()}</span>
        </div>
    `;
    input.value = "";
    chatBox.scrollTop = chatBox.scrollHeight;

    try {
        const response = await fetch("/get_response", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ message: userMessage })
        });

        const data = await response.json();

        // Display bot response (HTML supported)
        chatBox.innerHTML += `
            <div class='message bot'>
                <b>Lisa:</b> ${data.response} <span class="time">${getCurrentTime()}</span>
            </div>
        `;
        chatBox.scrollTop = chatBox.scrollHeight;

    } catch (error) {
        chatBox.innerHTML += `
            <div class='message bot'>
                <b>Lisa:</b> Sorry, something went wrong. Please try again.
            </div>
        `;
        chatBox.scrollTop = chatBox.scrollHeight;
        console.error(error);
    }
}
