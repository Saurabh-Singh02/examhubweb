class ExamTimer {
    constructor(duration, elementId, onComplete) {
        this.duration = duration; // in seconds
        this.element = document.getElementById(elementId);
        this.onComplete = onComplete;
        this.interval = null;
        this.timeLeft = duration;
        this.isRunning = false;
    }

    start() {
        if (this.isRunning) return;
        this.isRunning = true;
        
        this.interval = setInterval(() => {
            this.timeLeft--;
            this.updateDisplay();
            
            if (this.timeLeft <= 0) {
                this.stop();
                if (this.onComplete) this.onComplete();
            }
        }, 1000);
    }

    stop() {
        clearInterval(this.interval);
        this.isRunning = false;
    }

    reset() {
        this.stop();
        this.timeLeft = this.duration;
        this.updateDisplay();
    }

    updateDisplay() {
        const minutes = Math.floor(this.timeLeft / 60);
        const seconds = this.timeLeft % 60;
        this.element.textContent = `${String(minutes).padStart(2, '0')}:${String(seconds).padStart(2, '0')}`;
        
        // Add warning class when less than 5 minutes
        if (this.timeLeft < 300) {
            this.element.classList.add('text-red-600', 'font-bold');
        }
    }

    getTimeLeft() {
        return this.timeLeft;
    }
}