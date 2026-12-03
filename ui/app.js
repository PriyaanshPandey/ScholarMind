document.addEventListener('DOMContentLoaded', () => {
    // API Base URL fallback if page is loaded locally from file system
    const API_BASE = window.location.protocol === 'file:' ? 'http://127.0.0.1:8000' : '';

    // State management
    const state = {
        currentPage: 'home',
        papers: [],
        savedChats: [],
        chatHistory: [],
        selectedPaper: ''
    };

    // DOM Elements
    const navItems = document.querySelectorAll('.nav-item');
    const pageSections = document.querySelectorAll('.page-section');
    const homeSearchInput = document.getElementById('home-search-input');
    const homeAskBtn = document.getElementById('home-ask-btn');
    const chatInput = document.getElementById('chat-input');
    const chatSendBtn = document.getElementById('chat-send-btn');
    const chatMessages = document.getElementById('chat-messages');
    const paperSelect = document.getElementById('paper-select');
    const clearChatBtn = document.getElementById('clear-chat-btn');
    const saveChatBtn = document.getElementById('save-chat-btn');
    const queryLoader = document.getElementById('query-loader');
    const dropzone = document.getElementById('upload-dropzone');
    const fileInput = document.getElementById('file-input');
    const uploadProgressList = document.getElementById('upload-progress-list');
    const indexedPapersList = document.getElementById('indexed-papers-list');
    const recentPapersGrid = document.getElementById('recent-papers-grid');
    const savedChatsList = document.getElementById('saved-chats-list');

    // Library stats
    const statTotalPapers = document.getElementById('stat-total-papers');
    const statTotalChunks = document.getElementById('stat-total-chunks');
    const statTotalPages = document.getElementById('stat-total-pages');
    const libraryPapersGrid = document.getElementById('library-papers-grid');

    // Initialize application
    function init() {
        setupNavigation();
        setupSearchAndChat();
        setupUpload();
        fetchPapers();
        fetchSavedChats();
    }

    // Tab Navigation
    function setupNavigation() {
        navItems.forEach(item => {
            item.addEventListener('click', () => {
                const page = item.getAttribute('data-page');
                switchPage(page);
            });
        });
    }

    function switchPage(pageId) {
        state.currentPage = pageId;

        // Update nav UI
        navItems.forEach(btn => {
            if (btn.getAttribute('data-page') === pageId) {
                btn.classList.add('active');
            } else {
                btn.classList.remove('active');
            }
        });

        // Show/hide sections
        pageSections.forEach(section => {
            if (section.id === `page-${pageId}`) {
                section.classList.add('active');
            } else {
                section.classList.remove('active');
            }
        });

        // Trigger updates depending on page
        if (pageId === 'library') {
            updateLibraryView();
        } else if (pageId === 'saved') {
            fetchSavedChats();
        } else if (pageId === 'home') {
            renderRecentPapers();
        }
    }

    // Fetch and Manage Papers
    async function fetchPapers() {
        try {
            const response = await fetch(API_BASE + '/api/papers');
            if (response.ok) {
                state.papers = await response.json();
                updatePaperDropdown();
                renderRecentPapers();
                renderIndexedPapers();
            }
        } catch (error) {
            console.error('Error fetching papers:', error);
        }
    }

    function updatePaperDropdown() {
        if (!paperSelect) return;
        
        // Save current selection if any
        const currentVal = paperSelect.value;
        
        paperSelect.innerHTML = '<option value="">All Papers</option>';
        state.papers.forEach(paper => {
            const option = document.createElement('option');
            option.value = paper.name;
            option.textContent = paper.name;
            paperSelect.appendChild(option);
        });

        if (state.papers.some(p => p.name === currentVal)) {
            paperSelect.value = currentVal;
        } else {
            paperSelect.value = '';
        }
    }

    function renderRecentPapers() {
        if (!recentPapersGrid) return;
        
        if (state.papers.length === 0) {
            recentPapersGrid.innerHTML = `
                <div class="empty-library-card">
                    <svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke="currentColor" width="40" height="40" style="margin: 0 auto 12px auto; display: block;">
                        <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 6.253v13m0-13C10.832 5.477 9.246 5 7.5 5S4.168 5.477 3 6.253v13C4.168 18.477 5.754 18 7.5 18s3.332.477 4.5 1.253m0-13C13.168 5.477 14.754 5 16.5 5c1.747 0 3.332.477 4.5 1.253v13C19.832 18.477 18.247 18 16.5 18c-1.746 0-3.332.477-4.5 1.253" />
                    </svg>
                    <h3>No papers uploaded yet</h3>
                    <p>Head to Upload Papers to add your first research paper.</p>
                </div>
            `;
            return;
        }

        recentPapersGrid.innerHTML = '';
        const recents = state.papers.slice(-3).reverse();
        recents.forEach(paper => {
            const cleanName = paper.name.replace('.pdf', '');
            const card = document.createElement('div');
            card.className = 'paper-card';
            card.innerHTML = `
                <div class="paper-card-header">
                    <div class="paper-icon-container">
                        <svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
                        </svg>
                    </div>
                    <div>
                        <div class="paper-title" title="${paper.name}">${cleanName}</div>
                        <div class="paper-meta">${paper.num_pages || '?'} pages &middot; ${paper.num_chunks || '?'} chunks</div>
                        <div class="paper-upload-time">Uploaded ${paper.upload_time || ''}</div>
                    </div>
                </div>
                <div class="paper-card-actions">
                    <button class="action-link view-summary-btn" data-name="${paper.name}">Ask a Question</button>
                    <button class="bookmark-icon-btn">
                        <svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke="currentColor" width="18" height="18">
                            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M5 5a2 2 0 012-2h10a2 2 0 012 2v16l-7-3.5L5 21V5z" />
                        </svg>
                    </button>
                </div>
            `;
            recentPapersGrid.appendChild(card);
        });

        // Add action listeners to "Ask a Question" on home card
        recentPapersGrid.querySelectorAll('.view-summary-btn').forEach(btn => {
            btn.addEventListener('click', (e) => {
                const paperName = btn.getAttribute('data-name');
                if (paperSelect) {
                    paperSelect.value = paperName;
                }
                switchPage('ask');
            });
        });
    }

    function renderIndexedPapers() {
        if (!indexedPapersList) return;
        
        indexedPapersList.innerHTML = '';
        if (state.papers.length === 0) {
            indexedPapersList.innerHTML = '<div style="color: #64748B; font-size: 0.9rem; text-align: center; padding: 20px;">No indexed papers found.</div>';
            return;
        }

        state.papers.forEach((paper, idx) => {
            const row = document.createElement('div');
            row.className = 'indexed-paper-row';
            row.innerHTML = `
                <div class="indexed-paper-details">
                    <div class="icon-holder">
                        <svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
                        </svg>
                    </div>
                    <div>
                        <div class="indexed-paper-title">${paper.name}</div>
                        <div class="indexed-paper-meta">${paper.num_pages || '?'} pages &middot; ${paper.num_chunks || '?'} chunks &middot; Uploaded ${paper.upload_time || ''}</div>
                    </div>
                </div>
                <button class="btn-delete" data-index="${idx}" data-name="${paper.name}" title="Delete Paper">
                    <svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke="currentColor" width="20" height="20">
                        <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16" />
                    </svg>
                </button>
            `;
            indexedPapersList.appendChild(row);
        });

        // Setup delete events
        indexedPapersList.querySelectorAll('.btn-delete').forEach(btn => {
            btn.addEventListener('click', async (e) => {
                const paperName = btn.getAttribute('data-name');
                if (confirm(`Are you sure you want to delete "${paperName}"?`)) {
                    await deletePaper(paperName);
                }
            });
        });
    }

    async function deletePaper(paperName) {
        try {
            const response = await fetch(API_BASE + `/api/papers/${encodeURIComponent(paperName)}`, {
                method: 'DELETE'
            });
            if (response.ok) {
                await fetchPapers();
                if (state.currentPage === 'library') {
                    updateLibraryView();
                }
            } else {
                alert('Failed to delete paper');
            }
        } catch (error) {
            console.error('Error deleting paper:', error);
        }
    }

    function updateLibraryView() {
        if (!statTotalPapers || !statTotalChunks || !statTotalPages) return;

        const totalPapers = state.papers.length;
        const totalChunks = state.papers.reduce((sum, p) => sum + (p.num_chunks || 0), 0);
        const totalPages = state.papers.reduce((sum, p) => sum + (p.num_pages || 0), 0);

        statTotalPapers.textContent = totalPapers;
        statTotalChunks.textContent = totalChunks;
        statTotalPages.textContent = totalPages;

        if (!libraryPapersGrid) return;
        libraryPapersGrid.innerHTML = '';

        if (state.papers.length === 0) {
            libraryPapersGrid.innerHTML = `
                <div class="empty-library-card" style="width: 100%; grid-column: 1 / -1;">
                    <svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke="currentColor" width="40" height="40" style="margin: 0 auto 12px auto; display: block;">
                        <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 6.253v13m0-13C10.832 5.477 9.246 5 7.5 5S4.168 5.477 3 6.253v13C4.168 18.477 5.754 18 7.5 18s3.332.477 4.5 1.253m0-13C13.168 5.477 14.754 5 16.5 5c1.747 0 3.332.477 4.5 1.253v13C19.832 18.477 18.247 18 16.5 18c-1.746 0-3.332.477-4.5 1.253" />
                    </svg>
                    <h3>Your library is empty</h3>
                    <p>Upload research papers to start building your knowledge base.</p>
                </div>
            `;
            return;
        }

        state.papers.forEach(paper => {
            const cleanName = paper.name.replace('.pdf', '');
            const card = document.createElement('div');
            card.className = 'paper-card';
            card.innerHTML = `
                <div class="paper-card-header">
                    <div class="paper-icon-container">
                        <svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
                        </svg>
                    </div>
                    <div>
                        <div class="paper-title" title="${paper.name}">${cleanName}</div>
                        <div class="paper-meta">${paper.num_pages || '?'} pages &middot; ${paper.num_chunks || '?'} chunks</div>
                        <div class="paper-upload-time">Uploaded ${paper.upload_time || ''}</div>
                    </div>
                </div>
                <div class="paper-card-actions">
                    <button class="action-link ask-this-paper-btn" data-name="${paper.name}">Ask a Question</button>
                </div>
            `;
            libraryPapersGrid.appendChild(card);
        });

        libraryPapersGrid.querySelectorAll('.ask-this-paper-btn').forEach(btn => {
            btn.addEventListener('click', () => {
                const paperName = btn.getAttribute('data-name');
                if (paperSelect) {
                    paperSelect.value = paperName;
                }
                switchPage('ask');
            });
        });
    }

    // Search and Q&A Chat
    function setupSearchAndChat() {
        // Home Search Ask Button
        if (homeAskBtn) {
            homeAskBtn.addEventListener('click', () => {
                const q = homeSearchInput.value.trim();
                if (q) {
                    triggerQuestion(q);
                    homeSearchInput.value = '';
                }
            });
            homeSearchInput.addEventListener('keypress', (e) => {
                if (e.key === 'Enter') {
                    const q = homeSearchInput.value.trim();
                    if (q) {
                        triggerQuestion(q);
                        homeSearchInput.value = '';
                    }
                }
            });
        }

        // Example Question Buttons
        document.querySelectorAll('.example-btn').forEach(btn => {
            btn.addEventListener('click', () => {
                const q = btn.getAttribute('data-question');
                if (q) {
                    triggerQuestion(q);
                }
            });
        });

        // Ask Page Send Button
        if (chatSendBtn) {
            chatSendBtn.addEventListener('click', () => {
                sendUserMessage();
            });
            chatInput.addEventListener('keypress', (e) => {
                if (e.key === 'Enter') {
                    sendUserMessage();
                }
            });
        }

        // Clear Chat
        if (clearChatBtn) {
            clearChatBtn.addEventListener('click', () => {
                state.chatHistory = [];
                renderChatMessages();
            });
        }

        // Save Chat
        if (saveChatBtn) {
            saveChatBtn.addEventListener('click', async () => {
                if (state.chatHistory.length === 0) {
                    alert('Nothing to save. Start a conversation first.');
                    return;
                }
                try {
                    const response = await fetch(API_BASE + '/api/chats', {
                        method: 'POST',
                        headers: {
                            'Content-Type': 'application/json'
                        },
                        body: JSON.stringify({
                            messages: state.chatHistory
                        })
                    });
                    if (response.ok) {
                        alert('Chat saved successfully!');
                        fetchSavedChats();
                    } else {
                        alert('Failed to save chat');
                    }
                } catch (error) {
                    console.error('Error saving chat:', error);
                }
            });
        }
    }

    function triggerQuestion(questionText) {
        state.chatHistory = [];
        renderChatMessages();
        
        switchPage('ask');
        
        if (chatInput) {
            chatInput.value = questionText;
            sendUserMessage();
        }
    }

    async function sendUserMessage() {
        const queryText = chatInput.value.trim();
        if (!queryText) return;

        // Clear input
        chatInput.value = '';

        // Add user message to state
        state.chatHistory.push({
            role: 'user',
            content: queryText,
            timestamp: new Date().toISOString()
        });

        renderChatMessages();

        // Show loader
        if (queryLoader) queryLoader.classList.remove('hidden');

        try {
            const paperFilter = paperSelect ? paperSelect.value : '';
            const response = await fetch(API_BASE + '/api/query', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({
                    question: queryText,
                    source_filter: paperFilter || null
                })
            });

            if (queryLoader) queryLoader.classList.add('hidden');

            if (response.ok) {
                const data = await response.json();
                state.chatHistory.push({
                    role: 'assistant',
                    content: data.answer,
                    timestamp: new Date().toISOString()
                });
                renderChatMessages();
            } else {
                state.chatHistory.push({
                    role: 'assistant',
                    content: 'Error: Failed to fetch response. Make sure Ollama is running and correct models are pulled.',
                    timestamp: new Date().toISOString()
                });
                renderChatMessages();
            }
        } catch (error) {
            if (queryLoader) queryLoader.classList.add('hidden');
            state.chatHistory.push({
                role: 'assistant',
                content: `Error: ${error.message}. Make sure Ollama is running and correct models are pulled.`,
                timestamp: new Date().toISOString()
            });
            renderChatMessages();
        }
    }

    function renderChatMessages() {
        if (!chatMessages) return;

        if (state.chatHistory.length === 0) {
            chatMessages.innerHTML = `
                <div class="chat-empty-state">
                    <div class="empty-icon-container">
                        <svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke="currentColor" width="48" height="48">
                            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9.75 17L9 20l-1 1h8l-1-1-.75-3M3 13h18M5 17h14a2 2 0 002-2V5a2 2 0 00-2-2H5a2 2 0 00-2 2v10a2 2 0 002 2z" />
                        </svg>
                    </div>
                    <h3>Start a Conversation</h3>
                    <p>Type your question below to get AI-powered answers from your research papers.</p>
                </div>
            `;
            return;
        }

        chatMessages.innerHTML = '';
        state.chatHistory.forEach(msg => {
            const wrapper = document.createElement('div');
            wrapper.className = `chat-bubble-wrapper ${msg.role}`;
            wrapper.innerHTML = `
                <div class="chat-bubble">
                    ${formatMarkdown(msg.content)}
                </div>
            `;
            chatMessages.appendChild(wrapper);
        });

        // Scroll to bottom
        chatMessages.scrollTop = chatMessages.scrollHeight;
    }

    // Helper to format some simple markdown tags in chat bubbles
    function formatMarkdown(text) {
        if (!text) return '';
        // Escape HTML
        let clean = text
            .replace(/&/g, "&amp;")
            .replace(/</g, "&lt;")
            .replace(/>/g, "&gt;");

        // Convert bold
        clean = clean.replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>');
        // Convert italic
        clean = clean.replace(/\*(.*?)\*/g, '<em>$1</em>');
        // Convert code blocks
        clean = clean.replace(/```([\s\S]*?)```/g, '<pre><code>$1</code></pre>');
        // Convert inline code
        clean = clean.replace(/`(.*?)`/g, '<code>$1</code>');
        // Convert newlines to breaks
        clean = clean.replace(/\n/g, '<br>');

        return clean;
    }

    // Upload functionality
    function setupUpload() {
        if (!dropzone) return;

        // Open file picker
        dropzone.addEventListener('click', () => {
            fileInput.click();
        });

        // File drop handlers
        dropzone.addEventListener('dragover', (e) => {
            e.preventDefault();
            dropzone.classList.add('dragover');
        });

        dropzone.addEventListener('dragleave', () => {
            dropzone.classList.remove('dragover');
        });

        dropzone.addEventListener('drop', (e) => {
            e.preventDefault();
            dropzone.classList.remove('dragover');
            const files = e.dataTransfer.files;
            if (files.length > 0) {
                handleFileUploads(files);
            }
        });

        fileInput.addEventListener('change', () => {
            const files = fileInput.files;
            if (files.length > 0) {
                handleFileUploads(files);
            }
        });
    }

    async function handleFileUploads(files) {
        if (!uploadProgressList) return;
        
        const pdfFiles = Array.from(files).filter(f => f.type === 'application/pdf' || f.name.endsWith('.pdf'));
        if (pdfFiles.length === 0) {
            alert('Please select valid PDF documents.');
            return;
        }

        for (let file of pdfFiles) {
            const progressItem = document.createElement('div');
            progressItem.className = 'progress-item';
            progressItem.innerHTML = `
                <div class="progress-info">
                    <span class="progress-filename">${file.name}</span>
                    <span class="progress-status">
                        <div class="spinner"></div>
                        <span>Uploading & Indexing...</span>
                    </span>
                </div>
            `;
            uploadProgressList.appendChild(progressItem);

            const formData = new FormData();
            formData.append('file', file);

            try {
                const response = await fetch(API_BASE + '/api/upload', {
                    method: 'POST',
                    body: formData
                });

                if (response.ok) {
                    const result = await response.json();
                    progressItem.innerHTML = `
                        <div class="progress-info">
                            <span class="progress-filename" style="color: #10B981;">${file.name}</span>
                            <span class="progress-status" style="color: #10B981; font-weight: 600;">
                                Success: ${result.num_pages} pages, ${result.num_chunks} chunks indexed!
                            </span>
                        </div>
                    `;
                    // Refresh papers list
                    await fetchPapers();
                } else {
                    const err = await response.text();
                    progressItem.innerHTML = `
                        <div class="progress-info">
                            <span class="progress-filename" style="color: #EF4444;">${file.name}</span>
                            <span class="progress-status" style="color: #EF4444; font-weight: 600;">
                                Failed: ${err}
                            </span>
                        </div>
                    `;
                }
            } catch (error) {
                progressItem.innerHTML = `
                    <div class="progress-info">
                        <span class="progress-filename" style="color: #EF4444;">${file.name}</span>
                        <span class="progress-status" style="color: #EF4444; font-weight: 600;">
                            Error: ${error.message}
                        </span>
                    </div>
                `;
            }
        }
    }

    // Saved Chats accordion
    async function fetchSavedChats() {
        try {
            const response = await fetch(API_BASE + '/api/chats');
            if (response.ok) {
                state.savedChats = await response.json();
                renderSavedChats();
            }
        } catch (error) {
            console.error('Error fetching saved chats:', error);
        }
    }

    function renderSavedChats() {
        if (!savedChatsList) return;
        
        savedChatsList.innerHTML = '';
        
        if (state.savedChats.length === 0) {
            savedChatsList.innerHTML = `
                <div class="empty-library-card" style="margin: 0 auto; max-width: 480px;">
                    <svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke="currentColor" width="40" height="40" style="margin: 0 auto 12px auto; display: block;">
                        <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M8 12h.01M12 12h.01M16 12h.01M21 12c0 4.418-4.03 8-9 8a9.863 9.863 0 01-4.255-.949L3 20l1.395-3.72C3.512 15.042 3 13.574 3 12c0-4.418 4.03-8 9-8s9 3.582 9 8z" />
                    </svg>
                    <h3>No saved chats yet</h3>
                    <p>Use the Save Chat button on the Ask a Question page to keep conversations.</p>
                </div>
            `;
            return;
        }

        // Render saved chats (reversed order to show newest first)
        state.savedChats.slice().reverse().forEach((chat, idx) => {
            const realIndex = state.savedChats.length - 1 - idx;
            const chatCard = document.createElement('div');
            chatCard.className = 'saved-chat-card';
            
            let messagesHTML = '';
            chat.messages.forEach(msg => {
                const authorLabel = msg.role === 'user' ? 'You' : 'Scholar Minds';
                messagesHTML += `
                    <div class="saved-message ${msg.role}">
                        <div class="saved-message-author">${authorLabel}</div>
                        <div>${formatMarkdown(msg.content)}</div>
                    </div>
                `;
            });

            chatCard.innerHTML = `
                <div class="saved-chat-header">
                    <div class="saved-chat-info">
                        <div class="chat-icon-container">
                            <svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke="currentColor" width="20" height="20">
                                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M8 12h.01M12 12h.01M16 12h.01M21 12c0 4.418-4.03 8-9 8a9.863 9.863 0 01-4.255-.949L3 20l1.395-3.72C3.512 15.042 3 13.574 3 12c0-4.418 4.03-8 9-8s9 3.582 9 8z" />
                            </svg>
                        </div>
                        <div>
                            <span class="saved-chat-name">${chat.name}</span>
                            <div class="saved-chat-time">${chat.timestamp || ''}</div>
                        </div>
                    </div>
                    <div class="saved-chat-actions">
                        <button class="btn-delete delete-chat-btn" data-index="${realIndex}" title="Delete Saved Chat">
                            <svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke="currentColor" width="18" height="18">
                                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16" />
                            </svg>
                        </button>
                        <div class="expand-chevron">
                            <svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke="currentColor" width="20" height="20">
                                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M19 9l-7 7-7-7" />
                            </svg>
                        </div>
                    </div>
                </div>
                <div class="saved-chat-content">
                    ${messagesHTML}
                </div>
            `;

            // Toggle Expand/Collapse
            const header = chatCard.querySelector('.saved-chat-header');
            header.addEventListener('click', (e) => {
                if (e.target.closest('.delete-chat-btn')) return; // Avoid expanding when deleting
                chatCard.classList.toggle('expanded');
            });

            // Delete Saved Chat
            const deleteBtn = chatCard.querySelector('.delete-chat-btn');
            deleteBtn.addEventListener('click', async () => {
                if (confirm('Delete this saved chat transcript?')) {
                    await deleteSavedChat(realIndex);
                }
            });

            savedChatsList.appendChild(chatCard);
        });
    }

    async function deleteSavedChat(index) {
        try {
            const response = await fetch(API_BASE + `/api/chats/${index}`, {
                method: 'DELETE'
            });
            if (response.ok) {
                await fetchSavedChats();
            } else {
                alert('Failed to delete saved chat');
            }
        } catch (error) {
            console.error('Error deleting saved chat:', error);
        }
    }

    // Run init
    init();
});
