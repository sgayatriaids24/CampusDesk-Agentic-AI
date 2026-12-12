// ---------------------------------------------------------------------
// PWA: register service worker
// ---------------------------------------------------------------------

if ('serviceWorker' in navigator) {
  window.addEventListener('load', () => {
    navigator.serviceWorker
      .register('/service-worker.js')
      .catch(() => {});
  });
}


// ---------------------------------------------------------------------
// DOM ELEMENTS
// ---------------------------------------------------------------------

const form = document.getElementById('chat-form');
const input = document.getElementById('user-input');
const log = document.getElementById('log');

const micBtn = document.getElementById('mic-btn');
const themeToggle = document.getElementById('theme-toggle');

const pdfUpload = document.getElementById('pdf-upload');
const imageUpload = document.getElementById('image-upload');

const uploadStatus = document.getElementById('upload-status');
const documentSelect = document.getElementById('document-select');
const documentDetails = document.getElementById('document-details');
const documentDownload = document.getElementById('document-download');
const documentDelete = document.getElementById('document-delete');

const pdfActions = document.getElementById('pdf-actions');
const pdfActionButtons =
  document.querySelectorAll('.pdf-action');

const historyList =
  document.getElementById('history-list');

const historyToggle =
  document.getElementById('history-toggle');

const sidebar =
  document.querySelector('.sidebar');


let conversationHistory = [];
let activeConversationId = null;
let selectedDocumentId = null;

const csrfToken =
  document.querySelector('meta[name="csrf-token"]')?.content || '';

function secureFetch(url, options = {}) {
  const headers = new Headers(options.headers || {});
  headers.set('X-CSRFToken', csrfToken);
  return fetch(url, { ...options, headers });
}

async function loadDocuments(preferredId = selectedDocumentId) {
  try {
    const response = await secureFetch('/api/documents');
    if (!response.ok) throw new Error('Could not load your PDF library');
    const data = await response.json();
    const documents = data.documents || [];
    documentSelect.replaceChildren();

    const placeholder = document.createElement('option');
    placeholder.value = '';
    placeholder.textContent = documents.length ? 'Select a PDF…' : 'No PDFs uploaded yet';
    documentSelect.append(placeholder);

    for (const item of documents) {
      const option = document.createElement('option');
      option.value = item.id;
      option.textContent = item.filename;
      documentSelect.append(option);
    }

    const selected = documents.find((item) => item.id === preferredId) || documents[0] || null;
    selectedDocumentId = selected?.id || null;
    documentSelect.value = selectedDocumentId || '';
    showDocument(selected);
  } catch (error) {
    documentDetails.textContent = 'Your PDF library could not be loaded. Refresh to try again.';
    console.error(error);
  }
}

function showDocument(document) {
  selectedDocumentId = document?.id || null;
  pdfActions.hidden = !selectedDocumentId;
  documentDownload.hidden = !selectedDocumentId;
  documentDelete.hidden = !selectedDocumentId;
  if (!document) {
    documentDetails.textContent = 'Upload a text PDF to add it to your private library.';
    documentDownload.removeAttribute('href');
    return;
  }
  const size = `${Math.max(1, Math.round(document.size_bytes / 1024))} KB`;
  documentDetails.textContent = `${document.page_count} page${document.page_count === 1 ? '' : 's'} · ${size} · Ready for chat and study actions`;
  documentDownload.href = `/api/documents/${encodeURIComponent(document.id)}/download`;
}

documentSelect.addEventListener('change', () => {
  const selected = Array.from(documentSelect.options).find((option) => option.value === documentSelect.value);
  if (!selected?.value) {
    showDocument(null);
    return;
  }
  documentDetails.textContent = 'Loading PDF details…';
  secureFetch(`/api/documents/${encodeURIComponent(selected.value)}`)
    .then((response) => response.ok ? response.json() : Promise.reject(new Error('Could not inspect this PDF')))
    .then((data) => showDocument(data.document))
    .catch(() => { documentDetails.textContent = 'This PDF could not be opened. Refresh your library and try again.'; });
});

documentDelete.addEventListener('click', async () => {
  if (!selectedDocumentId) return;
  documentDelete.disabled = true;
  try {
    const response = await secureFetch(`/api/documents/${encodeURIComponent(selectedDocumentId)}`, { method: 'DELETE' });
    const data = await response.json();
    if (!response.ok) throw new Error(data.error?.message || 'PDF deletion failed');
    uploadStatus.textContent = 'PDF deleted from your library.';
    selectedDocumentId = null;
    await loadDocuments(null);
  } catch (error) {
    uploadStatus.textContent = error.message || 'PDF deletion failed. Please try again.';
  } finally {
    documentDelete.disabled = false;
  }
});

loadDocuments();


// ---------------------------------------------------------------------
// THEME TOGGLE
// ---------------------------------------------------------------------

function applyTheme(theme) {

  document.documentElement.setAttribute(
    'data-theme',
    theme
  );

  themeToggle.textContent =
    theme === 'dark'
      ? '☀️'
      : '🌙';

  localStorage.setItem(
    'campusdesk-theme',
    theme
  );
}


applyTheme(
  localStorage.getItem('campusdesk-theme') || 'light'
);


themeToggle.addEventListener('click', () => {

  const current =
    document.documentElement.getAttribute(
      'data-theme'
    );

  applyTheme(
    current === 'dark'
      ? 'light'
      : 'dark'
  );

});


// ---------------------------------------------------------------------
// SIDEBAR / HISTORY TOGGLE
// ---------------------------------------------------------------------

historyToggle.addEventListener('click', () => {

  sidebar.classList.toggle('open');

});


// ---------------------------------------------------------------------
// ADD QUESTION TO HISTORY
// ---------------------------------------------------------------------

function addToHistory(question) {

  const empty =
    historyList.querySelector(
      '.history-empty'
    );

  if (empty) {
    empty.remove();
  }


  const item =
    document.createElement('button');

  item.className =
    'history-item';

  item.textContent =
    question;

  item.title =
    question;


  item.onclick = () => {

    askSuggested(question);

  };


  historyList.prepend(item);

}


// ---------------------------------------------------------------------
// TEXT TO SPEECH
// ---------------------------------------------------------------------

function speakText(text) {

  if (!('speechSynthesis' in window)) {
    return;
  }

  window.speechSynthesis.cancel();


  const utterance =
    new SpeechSynthesisUtterance(text);

  utterance.rate = 1;
  utterance.pitch = 1;


  window.speechSynthesis.speak(
    utterance
  );

}


// ---------------------------------------------------------------------
// CHAT LOG
// ---------------------------------------------------------------------

function clearEmptyState() {

  const empty =
    log.querySelector('.empty-state');

  if (empty) {
    empty.remove();
  }

}


function addMessage(text, sender) {

  clearEmptyState();


  const row =
    document.createElement('div');

  row.className =
    `row ${sender}`;


  const msg =
    document.createElement('div');

  msg.className =
    'msg';


  const tag =
    document.createElement('span');

  tag.className =
    'tag';

  tag.textContent =
    sender === 'user'
      ? 'You'
      : 'CampusDesk AI';


  msg.appendChild(tag);


  msg.appendChild(
    document.createTextNode(text)
  );


  // ---------------------------------------------------------------
  // BOT ACTIONS
  // ---------------------------------------------------------------

  if (sender === 'bot' && text) {

    const actions =
      document.createElement('div');

    actions.className =
      'msg-actions';


    // COPY

    const copyBtn =
      document.createElement('button');

    copyBtn.className =
      'copy-btn';

    copyBtn.textContent =
      'Copy';


    copyBtn.onclick =
      async () => {

        try {

          await navigator.clipboard.writeText(
            text
          );

          copyBtn.textContent =
            'Copied';

          setTimeout(() => {

            copyBtn.textContent =
              'Copy';

          }, 1500);

        } catch {

          copyBtn.textContent =
            'Copy failed';

          setTimeout(() => {

            copyBtn.textContent =
              'Copy';

          }, 1500);

        }

      };


    // LISTEN

    const listenBtn =
      document.createElement('button');

    listenBtn.className =
      'copy-btn';

    listenBtn.textContent =
      'Listen';


    listenBtn.onclick =
      () => {

        speakText(text);

      };


    actions.appendChild(
      copyBtn
    );

    actions.appendChild(
      listenBtn
    );

    msg.appendChild(
      actions
    );

  }


  row.appendChild(msg);

  log.appendChild(row);


  log.scrollTop =
    log.scrollHeight;


  return row;

}


// ---------------------------------------------------------------------
// SUGGESTED QUESTIONS
// ---------------------------------------------------------------------

function askSuggested(question) {

  input.value =
    question;

  form.dispatchEvent(
    new Event('submit')
  );

}


window.askSuggested =
  askSuggested;


// ---------------------------------------------------------------------
// NORMAL CHAT
// ---------------------------------------------------------------------

form.addEventListener(
  'submit',
  async (e) => {

    e.preventDefault();


    const question =
      input.value.trim();


    if (!question) {
      return;
    }


    addMessage(
      question,
      'user'
    );


    addToHistory(
      question
    );


    input.value =
      '';


    const typingRow =
      addMessage(
        '',
        'bot'
      );


    const typingMsg =
      typingRow.querySelector(
        '.msg'
      );


    typingMsg.innerHTML +=
      `
      <span class="dots">
        <span></span>
        <span></span>
        <span></span>
      </span>
      `;


    try {

      const res =
        await secureFetch(
          '/chat',
          {
            method: 'POST',

            headers: {
              'Content-Type':
                'application/json'
            },

            body: JSON.stringify({

              message:
                question,

              conversation_id:
                activeConversationId,

              document_id:
                selectedDocumentId

            })

          }
        );


      if (!res.ok) {
        throw new Error(
          'Server error'
        );
      }


      const data =
        await res.json();

      activeConversationId = data.conversation_id;


      typingRow.remove();


      addMessage(
        data.reply,
        'bot'
      );


      conversationHistory.push({

        role: 'user',

        text: question

      });


      conversationHistory.push({

        role: 'bot',

        text: data.reply

      });


      if (
        conversationHistory.length > 20
      ) {

        conversationHistory =
          conversationHistory.slice(
            -20
          );

      }

    } catch (err) {

      console.error(err);


      typingRow.remove();


      addMessage(
        'Something went wrong. Please try again.',
        'bot'
      );

    }

  }
);


// ---------------------------------------------------------------------
// VOICE INPUT
// ---------------------------------------------------------------------

if (
  'webkitSpeechRecognition' in window ||
  'SpeechRecognition' in window
) {

  const SpeechRecognition =
    window.SpeechRecognition ||
    window.webkitSpeechRecognition;


  const recognition =
    new SpeechRecognition();


  recognition.continuous =
    false;

  recognition.lang =
    'en-US';


  let listening =
    false;


  micBtn.addEventListener(
    'click',
    () => {

      if (listening) {
        return;
      }


      recognition.start();


      listening =
        true;


      micBtn.classList.add(
        'listening'
      );


      micBtn.textContent =
        '●';

    }
  );


  recognition.onresult =
    (event) => {

      input.value =
        event
          .results[0][0]
          .transcript;

    };


  recognition.onend =
    () => {

      listening =
        false;


      micBtn.classList.remove(
        'listening'
      );


      micBtn.textContent =
        '🎤';

    };


  recognition.onerror =
    () => {

      listening =
        false;


      micBtn.classList.remove(
        'listening'
      );


      micBtn.textContent =
        '🎤';

    };

} else {

  micBtn.style.display =
    'none';

}


// ---------------------------------------------------------------------
// PDF UPLOAD
// ---------------------------------------------------------------------

pdfUpload.addEventListener(
  'change',
  async () => {

    const file =
      pdfUpload.files[0];


    if (!file) {
      return;
    }


    // Hide actions while uploading

    pdfActions.hidden =
      true;


    uploadStatus.textContent =
      `Uploading "${file.name}"...`;


    const formData =
      new FormData();


    formData.append(
      'file',
      file
    );


    try {

      const res =
        await secureFetch(
          '/upload',
          {
            method: 'POST',
            body: formData
          }
        );


      if (!res.ok) {
        const errorData = await res.json().catch(() => ({}));
        throw new Error(errorData.error?.message || 'PDF upload failed');
      }


      const data =
        await res.json();


      if (data.success) {

        uploadStatus.textContent =
          `✓ ${data.document.filename} — PDF ready`;


        const pdfLabel =
          document.querySelector(
            'label[for="pdf-upload"]'
          );


        if (pdfLabel) {

          pdfLabel.classList.add(
            'uploaded'
          );

        }


        await loadDocuments(data.document.id);


      } else {

        uploadStatus.textContent =
          `Upload failed: ${data.message}`;

      }

    } catch (err) {

      console.error(err);


      uploadStatus.textContent =
        err.message || 'PDF upload failed. Please try again.';

    }


    pdfUpload.value =
      '';

  }
);


// ---------------------------------------------------------------------
// IMAGE UPLOAD
// ---------------------------------------------------------------------

imageUpload.addEventListener(
  'change',
  async () => {

    const file =
      imageUpload.files[0];


    if (!file) {
      return;
    }


    uploadStatus.textContent =
      `Uploading "${file.name}"...`;


    const formData =
      new FormData();


    formData.append(
      'file',
      file
    );


    try {

      const res =
        await secureFetch(
          '/upload-image',
          {
            method: 'POST',
            body: formData
          }
        );


      if (!res.ok) {
        const errorData = await res.json().catch(() => ({}));
        throw new Error(errorData.error?.message || 'Image upload failed');
      }


      const data =
        await res.json();


      if (data.success) {

        uploadStatus.textContent =
          `✓ ${data.filename} — image ready`;


        const imageLabel =
          document.querySelector(
            'label[for="image-upload"]'
          );


        if (imageLabel) {

          imageLabel.classList.add(
            'uploaded'
          );

        }

      } else {

        uploadStatus.textContent =
          `Upload failed: ${data.message}`;

      }

    } catch (err) {

      console.error(err);


      uploadStatus.textContent =
        err.message || 'Image upload failed. Please try again.';

    }


    imageUpload.value =
      '';

  }
);


// ---------------------------------------------------------------------
// SMART PDF ACTIONS
// ---------------------------------------------------------------------

pdfActionButtons.forEach(
  (button) => {

    button.addEventListener(
      'click',
      async () => {

        const action =
          button.dataset.action;


        if (!action) {
          return;
        }


        // -----------------------------------------------------------
        // Disable all buttons while processing
        // -----------------------------------------------------------

        pdfActionButtons.forEach(
          (btn) => {

            btn.disabled =
              true;

          }
        );


        const originalText =
          button.innerHTML;


        button.innerHTML =
          `
          <span class="action-icon">⏳</span>

          <span>
            <strong>Working...</strong>
            <small>Analyzing your PDF</small>
          </span>
          `;


        // -----------------------------------------------------------
        // Show a temporary message
        // -----------------------------------------------------------

        const actionNames = {

          summarize:
            'Summarize this PDF',

          mcqs:
            'Generate MCQs from this PDF',

          exam_prep:
            'Create an exam-prep guide',

          key_points:
            'Extract the key points'

        };


        const userRequest =
          actionNames[action] ||
          'Analyze this PDF';


        addMessage(
          userRequest,
          'user'
        );


        const typingRow =
          addMessage(
            '',
            'bot'
          );


        const typingMsg =
          typingRow.querySelector(
            '.msg'
          );


        typingMsg.innerHTML +=
          `
          <span class="dots">
            <span></span>
            <span></span>
            <span></span>
          </span>
          `;


        try {

          const res =
            await secureFetch(
              '/pdf-action',
              {
                method: 'POST',

                headers: {
                  'Content-Type':
                    'application/json'
                },

                body: JSON.stringify({
                  action: action,
                  conversation_id: activeConversationId,
                  document_id: selectedDocumentId
                })

              }
            );


          if (!res.ok) {

            throw new Error(
              'PDF action failed'
            );

          }


          const data =
            await res.json();

          activeConversationId = data.conversation_id || activeConversationId;


          typingRow.remove();


          if (data.success) {

            addMessage(
              data.reply,
              'bot'
            );


            // Save action in conversation history

            conversationHistory.push({

              role: 'user',

              text: userRequest

            });


            conversationHistory.push({

              role: 'bot',

              text: data.reply

            });


            if (
              conversationHistory.length > 20
            ) {

              conversationHistory =
                conversationHistory.slice(
                  -20
                );

            }

          } else {

            addMessage(
              data.message ||
                'Could not process the PDF.',
              'bot'
            );

          }

        } catch (err) {

          console.error(err);


          typingRow.remove();


          addMessage(
            'Something went wrong while analyzing the PDF. Please try again.',
            'bot'
          );

        } finally {

          // ---------------------------------------------------------
          // Restore buttons
          // ---------------------------------------------------------

          pdfActionButtons.forEach(
            (btn) => {

              btn.disabled =
                false;

            }
          );


          button.innerHTML =
            originalText;

        }

      }
    );

  }
);
