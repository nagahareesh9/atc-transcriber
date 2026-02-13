// ATC Transcriber - Live Transcription Page

(function() {
    const socket = io();
    const transcriptList = document.getElementById('transcript-list');
    const emptyState = document.getElementById('empty-state');
    const recDot = document.getElementById('rec-indicator');
    const statusModel = document.getElementById('status-model');
    const statusLatency = document.getElementById('status-latency');
    const MAX_ENTRIES = 200;
    let latencies = [];

    socket.on('connect', function() {
        console.log('Connected to server');
    });

    socket.on('status', function(data) {
        if (statusModel) {
            const modelShort = data.model.split('/').pop().substring(0, 30);
            statusModel.textContent = modelShort;
        }
    });

    socket.on('transcript', function(data) {
        if (emptyState) emptyState.style.display = 'none';
        if (recDot) recDot.classList.add('active');

        // Track latency for average display
        latencies.push(data.latency_ms);
        if (latencies.length > 20) latencies.shift();
        const avgLatency = Math.round(latencies.reduce((a, b) => a + b, 0) / latencies.length);
        if (statusLatency) statusLatency.textContent = avgLatency + 'ms';

        // Create entry element
        const entry = document.createElement('div');
        const speakerClass = (data.speaker || 'unknown').toLowerCase();
        entry.className = 'transcript-entry speaker-' + speakerClass;

        // Confidence class
        let confClass = 'low';
        if (data.confidence > 0.85) confClass = 'high';
        else if (data.confidence > 0.7) confClass = 'mid';

        // Format timestamp
        let timeStr = '';
        if (data.timestamp) {
            const d = new Date(data.timestamp);
            timeStr = d.toLocaleTimeString('en-US', { hour12: false });
        }

        // Highlight callsigns in display text
        let displayText = data.display_text || data.text || '';
        if (data.callsigns && data.callsigns.length > 0) {
            data.callsigns.forEach(function(cs) {
                const raw = cs.raw;
                if (raw && displayText.includes(raw)) {
                    displayText = displayText.replace(
                        raw,
                        '<span class="callsign-highlight">' + raw + '</span>'
                    );
                }
            });
        }

        entry.innerHTML =
            '<div class="entry-meta">' +
                '<span class="entry-time">' + timeStr + '</span>' +
                '<span class="speaker-badge">' + (data.speaker || '?') + '</span>' +
                '<span class="confidence-badge conf-' + confClass + '">' +
                    Math.round(data.confidence * 100) + '%</span>' +
                '<span class="entry-latency">' + data.latency_ms + 'ms</span>' +
            '</div>' +
            '<div class="entry-text">' + displayText + '</div>';

        // Insert at top (newest first)
        transcriptList.insertBefore(entry, transcriptList.firstChild);

        // Trim old entries
        while (transcriptList.children.length > MAX_ENTRIES) {
            transcriptList.removeChild(transcriptList.lastChild);
        }
    });

    socket.on('disconnect', function() {
        console.log('Disconnected');
        if (recDot) recDot.classList.remove('active');
    });
})();
