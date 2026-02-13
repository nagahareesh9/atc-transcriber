// ATC Transcriber - Session Playback Page

(function() {
    const player = document.getElementById('player');
    if (!player) return;

    const entries = document.querySelectorAll('#session-transcript .transcript-entry');
    let currentHighlight = null;

    // Seek audio to transcript offset on click
    window.seekTo = function(offset) {
        player.currentTime = offset;
        if (player.paused) player.play();
    };

    // Playback speed controls
    window.setSpeed = function(speed) {
        player.playbackRate = speed;
        document.querySelectorAll('.speed-btn').forEach(function(btn) {
            btn.classList.toggle('active', parseFloat(btn.dataset.speed) === speed);
        });
    };

    // Highlight current transcript entry during playback
    player.addEventListener('timeupdate', function() {
        const t = player.currentTime;
        let active = null;

        entries.forEach(function(entry) {
            const offset = parseFloat(entry.dataset.offset);
            if (t >= offset) active = entry;
        });

        if (active !== currentHighlight) {
            if (currentHighlight) currentHighlight.classList.remove('highlight');
            if (active) {
                active.classList.add('highlight');
                active.scrollIntoView({ behavior: 'smooth', block: 'center' });
            }
            currentHighlight = active;
        }
    });
})();
