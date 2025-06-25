class Chatbot {
    constructor() {
        this.isOpen = false;
        this.messages = [];
        this.init();
    }
    
    init() {
        this.bindEvents();
        this.addWelcomeMessage();
    }
    
    bindEvents() {
        const toggle = document.getElementById('chatbotToggle');
        const close = document.getElementById('chatbotClose');
        const send = document.getElementById('chatbotSend');
        const input = document.getElementById('chatbotInput');
        
        toggle.addEventListener('click', () => this.toggleChat());
        close.addEventListener('click', () => this.closeChat());
        send.addEventListener('click', () => this.sendMessage());
        
        input.addEventListener('keypress', (e) => {
            if (e.key === 'Enter') {
                this.sendMessage();
            }
        });
    }
    
    toggleChat() {
        const popup = document.getElementById('chatbotPopup');
        this.isOpen = !this.isOpen;
        
        if (this.isOpen) {
            popup.style.display = 'flex';
            document.getElementById('chatbotInput').focus();
        } else {
            popup.style.display = 'none';
        }
    }
    
    closeChat() {
        const popup = document.getElementById('chatbotPopup');
        popup.style.display = 'none';
        this.isOpen = false;
    }
    
    addWelcomeMessage() {
        // Welcome message is already in HTML
    }
    
    sendMessage() {
        const input = document.getElementById('chatbotInput');
        const message = input.value.trim();
        
        if (!message) return;
        
        // Add user message
        this.addMessage(message, 'user');
        input.value = '';
        
        // Show typing indicator
        this.showTyping();
        
        // Simulate API call (replace with actual API call)
        setTimeout(() => {
            this.hideTyping();
            this.getBotResponse(message);
        }, 1000);
    }
    
    addMessage(text, sender) {
        const messagesContainer = document.getElementById('chatbotMessages');
        const messageDiv = document.createElement('div');
        messageDiv.className = `chatbot-message ${sender}-message`;
        
        if (sender === 'bot') {
            messageDiv.innerHTML = `<i class="fas fa-robot me-2"></i>${text}`;
        } else {
            messageDiv.innerHTML = `<i class="fas fa-user me-2"></i>${text}`;
        }
        
        messagesContainer.appendChild(messageDiv);
        messagesContainer.scrollTop = messagesContainer.scrollHeight;
    }
    
    showTyping() {
        const messagesContainer = document.getElementById('chatbotMessages');
        const typingDiv = document.createElement('div');
        typingDiv.className = 'chatbot-message bot-message typing-indicator';
        typingDiv.id = 'typingIndicator';
        typingDiv.innerHTML = '<i class="fas fa-robot me-2"></i>Typing...';
        
        messagesContainer.appendChild(typingDiv);
        messagesContainer.scrollTop = messagesContainer.scrollHeight;
    }
    
    hideTyping() {
        const typingIndicator = document.getElementById('typingIndicator');
        if (typingIndicator) {
            typingIndicator.remove();
        }
    }
    
    getBotResponse(userMessage) {
        // Simple local responses
        const responses = {
            'hello': 'Hello! How can I help you with your learning journey today?',
            'hi': 'Hi there! What can I assist you with?',
            'help': 'I can help you with course information, enrollment, and general questions about our LMS.',
            'courses': 'We offer Python Programming, Web Development, and Data Science courses. Would you like to know more about any of these?',
            'payment': 'You can enroll in courses through our payment page. We accept all major payment methods.',
            'support': 'For technical support, you can contact us via WhatsApp or email at support@lms.com',
            'price': 'Our courses range from $299 to $499. Check the course details for specific pricing.',
            'certificate': 'Yes! You will receive a certificate upon successful completion of any course.',
            'duration': 'Course durations vary from 8 to 12 weeks depending on the program.',
            'instructor': 'All our instructors are industry experts with years of teaching experience.'
        };
        
        const lowerMessage = userMessage.toLowerCase();
        let response = "I'm sorry, I didn't understand that. Can you please rephrase your question? You can ask about courses, payments, support, or certificates.";
        
        // Find matching response
        for (const [keyword, reply] of Object.entries(responses)) {
            if (lowerMessage.includes(keyword)) {
                response = reply;
                break;
            }
        }
        
        this.addMessage(response, 'bot');
    }
}

// Initialize chatbot when DOM is loaded
document.addEventListener('DOMContentLoaded', function() {
    new Chatbot();
});
