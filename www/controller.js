$(document).ready(function () {
    eel.expose(DisplayMessage);
    function DisplayMessage(message) {
        $(".siri-message li:first").text(message);
        $(".siri-message").textillate('start'); 

    }

    // Display hood
    eel.expose(ShowHood);
    function ShowHood() {
        $("#Oval").attr("hidden", false);
        $("#SiriWave").attr("hidden", true);
        $('.siri-message').textillate('out'); // Trigger animation when hidden
    }
    eel.expose(senderText)
    function senderText(message) {
        var chatBox = document.getElementById("chat-canvas-body");
        if (message.trim() !== "") {
            chatBox.innerHTML += `<div class="row justify-content-end mb-4">
            <div class = "width-size">
            <div class="sender_message">${message}</div>
        </div>`; 
    
            // Scroll to the bottom of the chat box
            chatBox.scrollTop = chatBox.scrollHeight;
        }
    }

    eel.expose(receiverText)
    function receiverText(message) {

        var chatBox = document.getElementById("chat-canvas-body");
        if (message.trim() !== "") {
            chatBox.innerHTML += `<div class="row justify-content-start mb-4">
            <div class = "width-size">
            <div class="receiver_message">${message}</div>
            </div>
        </div>`; 
    
            // Scroll to the bottom of the chat box
            chatBox.scrollTop = chatBox.scrollHeight;
        }
        
    }

    eel.expose(logAgentActivity);
    function logAgentActivity(time, tool, action, status) {
        var logBox = document.getElementById("activity-log-body");
        if (logBox) {
            var statusBadge = status 
                ? '<span class="badge bg-success" style="font-size:0.65rem;">✓ Success</span>' 
                : '<span class="badge bg-danger" style="font-size:0.65rem;">✗ Failed</span>';
            logBox.innerHTML += `
                <div class="activity-entry mb-2 p-2" style="background: rgba(0, 210, 255, 0.08); border-left: 3px solid #00d2ff; border-radius: 4px;">
                    <div class="d-flex justify-content-between text-muted" style="font-size: 0.75rem;">
                        <span>${time}</span>
                        <span>${statusBadge}</span>
                    </div>
                    <div class="text-info fw-bold" style="font-size: 0.85rem;">${tool}</div>
                    <div class="text-light" style="font-size: 0.8rem; word-break: break-word;">${action}</div>
                </div>
            `;
            logBox.scrollTop = logBox.scrollHeight;
        }
    }
});