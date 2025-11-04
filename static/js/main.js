// API Base URL
const API_BASE = '';

// Helper function for API calls
async function apiCall(endpoint, method = 'GET', data = null) {
    const options = {
        method,
        headers: {
            'Content-Type': 'application/json'
        },
        credentials: 'include'
    };
    
    if (data) {
        options.body = JSON.stringify(data);
    }
    
    try {
        const response = await fetch(`${API_BASE}${endpoint}`, options);
        const result = await response.json();
        
        if (!response.ok) {
            // Handle unauthorized error by redirecting to login
            if (response.status === 401) {
                window.location.href = '/login';
            }
            throw new Error(result.error || 'Request failed');
        }
        
        return result;
    } catch (error) {
        throw error;
    }
}

// Show message
function showMessage(message, type = 'success') {
    // Remove existing message first
    const existingMessage = document.querySelector('.message');
    if (existingMessage) {
        existingMessage.remove();
    }
    
    const messageDiv = document.createElement('div');
    messageDiv.className = `message ${type}`;
    messageDiv.textContent = message;
    
    document.body.appendChild(messageDiv);
    
    setTimeout(() => messageDiv.remove(), 4000);
}

// Signup functionality
async function handleSignup(event) {
    event.preventDefault();
    
    const email = document.getElementById('email').value;
    const password = document.getElementById('password').value;
    
    try {
        const result = await apiCall('/signup', 'POST', { email, password });
        localStorage.setItem('temp_user_id', result.user_id);
        window.location.href = '/verify-otp';
    } catch (error) {
        showMessage(error.message, 'error');
    }
}

// Login functionality
async function handleLogin(event) {
    event.preventDefault();
    
    const email = document.getElementById('email').value;
    const password = document.getElementById('password').value;
    
    try {
        const result = await apiCall('/login', 'POST', { email, password });
        localStorage.setItem('temp_user_id', result.user_id);
        // --- Redirect to dashboard on successful login ---
        window.location.href = '/verify-otp';
    } catch (error) {
        showMessage(error.message, 'error');
    }
}

// Verify OTP
async function handleVerifyOTP(event) {
    event.preventDefault();
    
    const otp_code = document.getElementById('otp').value;
    const user_id = localStorage.getItem('temp_user_id');
    
    try {
        await apiCall('/verify-otp', 'POST', { user_id, otp_code });
        localStorage.removeItem('temp_user_id');
        // --- Redirect to the main dashboard page ---
        window.location.href = '/dashboard';
    } catch (error) {
        showMessage(error.message, 'error');
    }
}

// --- GOAL FUNCTIONS REMOVED ---

// Create Reminder
async function handleCreateReminder(event) {
    event.preventDefault();
    
    const title = document.getElementById('reminder-title').value;
    const description = document.getElementById('reminder-description').value;
    const auto_complete = document.getElementById('auto-complete-check').checked;
    
    const schedules = [];
    document.querySelectorAll('.schedule-input').forEach(input => {
        if (input.value) {
            schedules.push(input.value);
        }
    });

    if (schedules.length === 0) {
        showMessage('You must add at least one schedule time.', 'error');
        return;
    }
    
    try {
        await apiCall('/reminders', 'POST', {
            title,
            description,
            schedules,
            auto_complete
        });
        
        showMessage('Reminder created successfully!');
        loadReminders(); // Reload active reminders
        
        // Clear form
        event.target.reset();
        document.getElementById('schedules-container').innerHTML = '<input type="datetime-local" class="schedule-input" required>';

    } catch (error) {
        showMessage(error.message, 'error');
    }
}

/**
 * Helper function to create a reminder card
 * @param {object} reminder - The reminder object
 * @param {boolean} isHistory - If true, style as a history card
 */
function createReminderCard(reminder, isHistory = false) {
    const card = document.createElement('div');
    card.className = isHistory ? 'card history-card' : 'card';
    
    // Format schedules
    const schedulesHtml = reminder.schedules.map(s => {
        const date = new Date(s.datetime);
        const status = s.sent ? '✓ Sent' : '⏳ Pending';
        const statusColor = s.sent ? '#27ae60' : '#f39c12';
        return `
            <li style="color: ${statusColor};">
                ${date.toLocaleString()} - ${status}
            </li>
        `;
    }).join('');
    
    // Auto-reminder status
    const autoText = reminder.auto_complete ? 
        '<p style="color: #667eea; font-weight: bold;">(Auto-reminders active)</p>' : '';

    // Card buttons
    const buttonsHtml = isHistory ? `
        <button class.="btn btn-danger" onclick="deleteReminder(${reminder.id})">
            Delete
        </button>
    ` : `
        <button class.="btn btn-success" onclick="completeReminder(${reminder.id})">
            ✓ Mark as Complete
        </button>
        <button class.="btn btn-danger" onclick="deleteReminder(${reminder.id})">
            Delete
        </button>
    `;

    card.innerHTML = `
        <div class="card-content">
            <h3>${reminder.title}</h3>
            <p>${reminder.description || 'No description'}</p>
            ${autoText}
            <strong>Scheduled Times:</strong>
            <ul style="margin-top: 10px;">
                ${schedulesHtml}
            </ul>
        </div>
        <div class="card-actions">
            ${buttonsHtml}
        </div>
    `;
    return card;
}

// Load ACTIVE Reminders
async function loadReminders() {
    const container = document.getElementById('reminders-list');
    container.innerHTML = '<p class="loading-text">Loading reminders...</p>';
    
    try {
        const reminders = await apiCall('/reminders');
        
        if (reminders.length === 0) {
            container.innerHTML = '<p class="loading-text">No active reminders. Create one!</p>';
            return;
        }
        
        container.innerHTML = '';
        reminders.forEach(reminder => {
            container.appendChild(createReminderCard(reminder, false));
        });
    } catch (error) {
        container.innerHTML = `<p class="loading-text" style="color: #c00;">${error.message}</p>`;
    }
}

// --- NEW: Load COMPLETED Reminders (History) ---
async function loadHistory() {
    const container = document.getElementById('history-list');
    container.innerHTML = '<p class="loading-text">Loading history...</p>';

    try {
        const reminders = await apiCall('/reminders/history');
        
        if (reminders.length === 0) {
            container.innerHTML = '<p class="loading-text">No completed reminders found.</p>';
            return;
        }
        
        container.innerHTML = '';
        reminders.forEach(reminder => {
            container.appendChild(createReminderCard(reminder, true));
        });
    } catch (error) {
        container.innerHTML = `<p class="loading-text" style="color: #c00;">${error.message}</p>`;
    }
}

// --- NEW: Mark Reminder as Complete ---
async function completeReminder(reminderId) {
    try {
        await apiCall(`/reminders/complete/${reminderId}`, 'POST');
        showMessage('Reminder moved to history!', 'success');
        loadReminders(); // Reload the active list
    } catch (error) {
        showMessage(error.message, 'error');
    }
}

// Delete Reminder
async function deleteReminder(reminderId) {
    const confirmMsg = 'Are you sure you want to permanently delete this reminder?';
    if (!confirm(confirmMsg)) {
        return;
    }
    
    try {
        await apiCall(`/reminders/${reminderId}`, 'DELETE');
        showMessage('Reminder deleted!', 'success');
        // Reload whichever view is active
        loadReminders();
        loadHistory();
    } catch (error) {
        showMessage(error.message, 'error');
    }
}

// --- COUNTDOWN FUNCTIONS REMOVED ---

// Add Schedule Input
function addScheduleInput() {
    const container = document.getElementById('schedules-container');
    const input = document.createElement('input');
    input.type = 'datetime-local';
    input.className = 'schedule-input';
    // --- Removed required from here, handled in create function ---
    input.style.marginTop = '10px';
    container.appendChild(input);
}