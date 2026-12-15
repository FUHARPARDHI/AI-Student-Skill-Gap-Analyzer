document.addEventListener('DOMContentLoaded', function () {
    const dropZone = document.getElementById('dropZone');
    const fileInput = document.getElementById('resumeFileInput');
    const fileDetails = document.getElementById('fileDetails');
    const dropPrompt = document.querySelector('.drop-zone-prompt');
    const fileNameDisplay = document.getElementById('fileNameDisplay');
    const fileSizeDisplay = document.getElementById('fileSizeDisplay');
    const removeFileBtn = document.getElementById('removeFileBtn');
    const sampleRadios = document.querySelectorAll('input[name="use_sample"]');
    const jobTitleInput = document.getElementById('jobTitleInput');
    const jobDescTextarea = document.getElementById('jobDescTextarea');
    const analyzeForm = document.getElementById('analyzeForm');
    const submitBtn = document.getElementById('submitBtn');

    // Job Description Presets
    const presets = {
        python_backend: {
            title: "Python Backend Developer",
            desc: "We are looking for a skilled Python Developer to build and maintain backend web services.\n\nKey Requirements:\n- 2+ years of experience with Python and web frameworks such as Flask or Django.\n- Strong understanding of relational databases (SQL, PostgreSQL, SQLite).\n- Experience designing and building RESTful APIs.\n- Familiarity with version control using Git and GitHub.\n- Experience with Docker and AWS cloud deployment is a plus.\n- Strong problem-solving, communication, and Agile team collaboration skills."
        },
        fullstack: {
            title: "Full Stack Web Developer",
            desc: "Join our development team to create scalable user-facing web applications.\n\nQualifications:\n- Proficiency in Python, Flask, HTML5, CSS3, and JavaScript.\n- Responsive frontend UI design using Bootstrap or Tailwind CSS.\n- Database query design with SQL and PostgreSQL.\n- Working knowledge of Git, REST APIs, and Unit Testing.\n- Exposure to Docker containers and CI/CD pipelines.\n- Good team communication and problem-solving mindset."
        },
        data_analyst: {
            title: "Data Analyst",
            desc: "We are hiring a Data Analyst to transform complex data into actionable business insights.\n\nRequirements:\n- Proficiency in Python and data manipulation libraries (Pandas, NumPy).\n- Strong SQL query writing skills across relational databases.\n- Hands-on experience with Data Visualization and Business Intelligence tools (Tableau, Power BI).\n- Experience with Git and Agile methodologies.\n- Excellent communication skills and analytical problem-solving abilities."
        }
    };

    // Quick Fill Buttons Handler
    const quickFillBtns = document.querySelectorAll('.quick-fill-btn');
    quickFillBtns.forEach(btn => {
        btn.addEventListener('click', function () {
            const key = this.getAttribute('data-preset');
            if (presets[key]) {
                if (jobTitleInput) jobTitleInput.value = presets[key].title;
                if (jobDescTextarea) {
                    jobDescTextarea.value = presets[key].desc;
                    jobDescTextarea.focus();
                }
            }
        });
    });

    // File Drop Zone Event Listeners
    if (dropZone && fileInput) {
        // Prevent default drag behaviors
        ['dragenter', 'dragover', 'dragleave', 'drop'].forEach(eventName => {
            dropZone.addEventListener(eventName, preventDefaults, false);
            document.body.addEventListener(eventName, preventDefaults, false);
        });

        // Highlight drop zone when dragging over
        ['dragenter', 'dragover'].forEach(eventName => {
            dropZone.addEventListener(eventName, () => dropZone.classList.add('dragover'), false);
        });

        ['dragleave', 'drop'].forEach(eventName => {
            dropZone.addEventListener(eventName, () => dropZone.classList.remove('dragover'), false);
        });

        // Handle dropped files and attach the PDF to the hidden file input
        dropZone.addEventListener('drop', function (e) {
            const dt = e.dataTransfer;
            const files = dt.files;
            if (files.length > 0) {
                const droppedFile = files[0];
                if (droppedFile.name.toLowerCase().endsWith('.pdf')) {
                    const transfer = new DataTransfer();
                    transfer.items.add(droppedFile);
                    fileInput.files = transfer.files;
                }
                handleFile(droppedFile);
            }
        });

        // Handle file selected from file picker
        fileInput.addEventListener('change', function () {
            if (this.files.length > 0) {
                handleFile(this.files[0]);
            }
        });

        // Remove file button
        if (removeFileBtn) {
            removeFileBtn.addEventListener('click', function (e) {
                e.stopPropagation();
                resetFileInput();
            });
        }
    }

    function preventDefaults(e) {
        e.preventDefault();
        e.stopPropagation();
    }

    function handleFile(file) {
        if (!file.name.toLowerCase().endsWith('.pdf')) {
            alert('Please select a PDF document (.pdf).');
            return;
        }

        // Uncheck any pre-loaded sample radios
        sampleRadios.forEach(radio => radio.checked = false);

        // Display file details
        fileNameDisplay.textContent = file.name;
        fileSizeDisplay.textContent = formatBytes(file.size);

        dropPrompt.classList.add('d-none');
        fileDetails.classList.remove('d-none');
    }

    function resetFileInput() {
        if (fileInput) fileInput.value = '';
        if (dropPrompt) dropPrompt.classList.remove('d-none');
        if (fileDetails) fileDetails.classList.add('d-none');
    }

    function formatBytes(bytes, decimals = 1) {
        if (bytes === 0) return '0 Bytes';
        const k = 1024;
        const dm = decimals < 0 ? 0 : decimals;
        const sizes = ['Bytes', 'KB', 'MB', 'GB'];
        const i = Math.floor(Math.log(bytes) / Math.log(k));
        return parseFloat((bytes / Math.pow(k, i)).toFixed(dm)) + ' ' + sizes[i];
    }

    // Preloaded sample radios selection resets uploaded file display
    sampleRadios.forEach(radio => {
        radio.addEventListener('change', function () {
            if (this.checked) {
                resetFileInput();
            }
        });
    });

    // Form Submission Feedback
    if (analyzeForm && submitBtn) {
        analyzeForm.addEventListener('submit', function (e) {
            const hasFile = fileInput && fileInput.files.length > 0;
            const hasSample = Array.from(sampleRadios).some(r => r.checked);

            if (!hasFile && !hasSample) {
                e.preventDefault();
                alert('Please upload a PDF resume or select one of the pre-loaded sample resumes.');
                return;
            }

            if (!jobDescTextarea.value.trim()) {
                e.preventDefault();
                alert('Please enter or paste a Job Description.');
                jobDescTextarea.focus();
                return;
            }

            // Show loading state
            submitBtn.disabled = true;
            submitBtn.innerHTML = `
                <span class="spinner-border spinner-border-sm me-2" role="status" aria-hidden="true"></span>
                Analyzing Resume...
            `;
        });
    }
});
