// File drag-and-drop and input listeners
document.getElementById('fileInput').addEventListener('change', function (e) {
    if (e.target.files.length > 0) {
        handleUpload(e.target.files[0]);
    }
});

const dropZone = document.getElementById('dropZone');
dropZone.addEventListener('dragover', (e) => {
    e.preventDefault();
    dropZone.classList.add('dragover');
});

dropZone.addEventListener('dragleave', () => {
    dropZone.classList.remove('dragover');
});

dropZone.addEventListener('drop', (e) => {
    e.preventDefault();
    dropZone.classList.remove('dragover');
    if (e.dataTransfer.files.length > 0) {
        handleUpload(e.dataTransfer.files[0]);
    }
});

let currentReportId = null;

async function handleUpload(file) {
    if (!file) return;

    console.log("[Client] Uploading file:", file.name);
    const formData = new FormData();
    formData.append('file', file);

    const loader = document.getElementById('loader');
    const resultsArea = document.getElementById('resultsArea');

    // Reset UI state for new upload
    loader.style.display = 'block';
    resultsArea.style.display = 'none';

    // Clear old simple explanation if exists
    const simpleText = document.getElementById('simpleExplanationText');
    if (simpleText) {
        simpleText.textContent = '';
        simpleText.style.display = 'none';
    }

    try {
        const response = await fetch('/analyze', {
            method: 'POST',
            body: formData
        });

        if (!response.ok) {
            const errData = await response.json();
            throw new Error(errData.error || 'Server error');
        }

        const data = await response.json();
        console.log("[Client] Analysis received:", data.report_type);

        if (data.success) {
            currentReportId = data.report_id || data._id; // Store ID
            displayResults(data);
            refreshReportList(); // Refresh the history sidebar
            // Clear file input so same file can be re-uploaded if needed
            document.getElementById('fileInput').value = '';
        } else {
            alert('Error: ' + data.error);
        }
    } catch (error) {
        console.error('[Client] Upload failed:', error);
        alert('Upload failed: ' + error.message);
    } finally {
        loader.style.display = 'none';
    }
}

function displayResults(data) {
    console.log("[Client] Displaying results for:", data.report_type);
    currentReportId = data.report_id || data._id; // Store ID for downloads
    const resultsArea = document.getElementById('resultsArea');
    resultsArea.style.display = 'block';

    // === Report Type Badge ===
    const reportTypeLabel = document.getElementById('reportTypeLabel');
    reportTypeLabel.textContent = data.report_type_label || '📄 Report';

    // === Patient Info ===
    if (data.patient) {
        document.getElementById('pName').textContent = data.patient.name || 'Not Found';
        document.getElementById('pAge').textContent = data.patient.age || 'Not Found';
        document.getElementById('pGender').textContent = data.patient.gender || 'Not Found';
        document.getElementById('pDate').textContent = data.patient.date || 'Not Found';
    }

    // === Clinical Summary ===
    document.getElementById('summaryText').textContent = data.summary || '';

    // === Accuracy/OCR Score ===
    if (data.accuracy) {
        let confidence = (data.accuracy.overall * 10);
        document.getElementById('overallScore').textContent = confidence + '%';
        if (document.getElementById('ocrWarning')) {
            if (confidence < 70) {
                document.getElementById('ocrWarning').style.display = 'block';
            } else {
                document.getElementById('ocrWarning').style.display = 'none';
            }
        }
    }

    // Hide all section cards first, then show what's needed
    hideAllSections();

    // === ROUTE BY REPORT TYPE ===
    const reportType = data.report_type || 'blood_test';

    if (reportType === 'radiology') {
        displayRadiology(data.radiology);
    } else if (reportType === 'prescription') {
        displayPrescription(data.prescription);
    } else {
        displayBloodTest(data);
    }

    // Smooth scroll to results
    resultsArea.scrollIntoView({ behavior: 'smooth' });
}

function hideAllSections() {
    document.getElementById('labResultsCard').style.display = 'none';
    document.getElementById('abnormalCard').style.display = 'none';
    document.getElementById('radiologyCard').style.display = 'none';
    document.getElementById('prescriptionCard').style.display = 'none';
    document.getElementById('historyCard').style.display = 'none';
    document.getElementById('eduCard').style.display = 'none';
}

// ===== BLOOD TEST DISPLAY =====
function displayBloodTest(data) {
    const labResultsCard = document.getElementById('labResultsCard');
    labResultsCard.style.display = 'block';

    const medicalTerms = {
        "Hemoglobin": "Protein that carries oxygen in red blood cells",
        "LDL": "Bad cholesterol linked to heart disease",
        "Creatinine": "Indicator of kidney function",
        "WBC": "White blood cells fighting infections",
        "Cholesterol": "Fatty substance in blood",
        "Triglycerides": "Type of fat in your blood",
        "Platelets": "Cells that help blood clot"
    };

    // Populate table
    const tableBody = document.getElementById('resultsTable');
    tableBody.innerHTML = '';
    if (data.results && data.results.length > 0) {
        data.results.forEach(res => {
            let tooltipHtml = '';
            let testUpper = (res.test_name || '').toUpperCase();
            for (let key in medicalTerms) {
                if (testUpper.includes(key.toUpperCase())) {
                    tooltipHtml = `<div class="tooltip">ℹ️<span class="tooltiptext">${medicalTerms[key]}</span></div>`;
                    break;
                }
            }

            const row = document.createElement('tr');
            row.innerHTML = `
                <td>${res.test_name} ${tooltipHtml}</td>
                <td>${res.value}</td>
                <td>${res.unit}</td>
                <td class="status-${(res.status || 'NORMAL').toUpperCase().replace(/\s+/g, '-')}">${res.status || 'NORMAL'}</td>
            `;
            tableBody.appendChild(row);
        });
    }

    // Abnormal Findings
    const abnormalCard = document.getElementById('abnormalCard');
    const abnormalList = document.getElementById('abnormalList');
    abnormalList.innerHTML = '';
    const abnormalItems = (data.results || []).filter(r =>
        !['NORMAL', 'OPTIMAL', 'NEAR OPTIMAL', 'PROTECTIVE'].includes(r.status.toUpperCase())
    );
    if (abnormalItems.length > 0) {
        abnormalCard.style.display = 'block';
        abnormalItems.forEach(item => {
            const p = document.createElement('p');
            p.style.marginBottom = '0.5rem';
            p.innerHTML = `<strong>${item.test_name}:</strong> ${item.value} ${item.unit} [${item.status}] (Reference: ${item.reference})`;
            abnormalList.appendChild(p);
        });
    }

    // Patient Education
    const eduCard = document.getElementById('eduCard');
    const eduContent = document.getElementById('eduContent');
    eduContent.innerHTML = '';
    if (data.education && data.education.length > 0) {
        eduCard.style.display = 'block';
        data.education.forEach(edu => {
            const div = document.createElement('div');
            div.className = 'edu-item';
            div.innerHTML = `
                <h4>${edu.topic}</h4>
                <p><strong>What it means:</strong> ${edu.meaning}</p>
                <p><strong>Why it happens:</strong> ${edu.causes}</p>
                <p><strong>Tips:</strong> ${edu.tips}</p>
            `;
            eduContent.appendChild(div);
        });
    }

    // Historical Trend
    const historyCard = document.getElementById('historyCard');
    const chartCanvas = document.getElementById('healthChart');
    historyCard.style.display = 'block';

    if (data.history && data.history.length > 0) {
        // Find if improved
        if (data.history.length >= 2) {
            let latest = data.history[data.history.length - 1].value;
            let previous = data.history[data.history.length - 2].value;
            let msg = "Your values are stable.";
            if (latest > previous) msg = "Your test level is increasing compared to previous reports.";
            else if (latest < previous) msg = "Your test level is decreasing compared to previous reports.";
            if (document.getElementById('trendInterpretation')) {
                document.getElementById('trendInterpretation').textContent = msg;
            }
        }
        chartCanvas.style.display = 'block';
        renderChart(data.history);
    } else {
        chartCanvas.style.display = 'none';
        if (document.getElementById('trendInterpretation')) {
            document.getElementById('trendInterpretation').textContent = 'No previous lab records available to analyze trends.';
        }
        // Remove old fallback message if exists
        const existingMsg = historyCard.querySelector('.no-history-msg');
        if (existingMsg) existingMsg.remove();
        const msg = document.createElement('p');
        msg.className = 'no-history-msg';
        msg.style.cssText = 'color: var(--text-muted); margin-top: 1rem; font-style: italic;';
        msg.textContent = 'No previous lab records available to analyze trends. Upload multiple reports over time to track your health progress.';
        historyCard.appendChild(msg);
    }
}

// ===== RADIOLOGY DISPLAY =====
function displayRadiology(radiology) {
    const radiologyCard = document.getElementById('radiologyCard');
    radiologyCard.style.display = 'block';

    const content = document.getElementById('radiologyContent');
    content.innerHTML = '';

    if (!radiology) {
        content.innerHTML = '<p style="color: var(--text-muted);">No radiology data available.</p>';
        return;
    }

    // Detected Terms Table
    if (radiology.detected_terms && radiology.detected_terms.length > 0) {
        const termSection = document.createElement('div');
        termSection.innerHTML = `<h4 style="margin-bottom:0.75rem; color: var(--primary);">🔍 Key Terms Found</h4>`;
        radiology.detected_terms.forEach(t => {
            const item = document.createElement('div');
            item.style.cssText = 'margin-bottom: 0.75rem; padding: 0.5rem 0; border-bottom: 1px solid rgba(255,255,255,0.07);';
            item.innerHTML = `<strong>${t.term}:</strong> <span style="color: var(--text-muted);">${t.explanation}</span>`;
            termSection.appendChild(item);
        });
        content.appendChild(termSection);
    }

    // Findings
    if (radiology.findings && radiology.findings.length > 0 && radiology.findings[0] !== 'Findings section not clearly identified in the report.') {
        const findingsDiv = document.createElement('div');
        findingsDiv.style.marginTop = '1rem';
        findingsDiv.innerHTML = `<h4 style="color: var(--primary); margin-bottom: 0.5rem;">📋 Findings</h4>`;
        radiology.findings.forEach(f => {
            const p = document.createElement('p');
            p.style.color = 'var(--text-muted)';
            p.style.marginBottom = '0.3rem';
            p.textContent = f;
            findingsDiv.appendChild(p);
        });
        content.appendChild(findingsDiv);
    }

    // Impression
    if (radiology.impression && radiology.impression.length > 0 && radiology.impression[0] !== 'Impression section not clearly identified in the report.') {
        const impressionDiv = document.createElement('div');
        impressionDiv.style.marginTop = '1rem';
        impressionDiv.innerHTML = `<h4 style="color: var(--primary); margin-bottom: 0.5rem;">💡 Impression</h4>`;
        radiology.impression.forEach(i => {
            const p = document.createElement('p');
            p.style.color = 'var(--text-muted)';
            p.textContent = i;
            impressionDiv.appendChild(p);
        });
        content.appendChild(impressionDiv);
    }

    // Education card
    const eduCard = document.getElementById('eduCard');
    eduCard.style.display = 'block';
    const eduContent = document.getElementById('eduContent');
    eduContent.innerHTML = `<p style="color: var(--text-muted); font-style:italic;">Radiology results require clinical evaluation. The terms above describe what was observed in your imaging study. Always discuss these findings with your treating doctor who has your full medical history.</p>`;
}

// ===== PRESCRIPTION DISPLAY =====
function displayPrescription(prescription) {
    const prescriptionCard = document.getElementById('prescriptionCard');
    prescriptionCard.style.display = 'block';

    const content = document.getElementById('prescriptionContent');
    content.innerHTML = '';

    if (!prescription || !prescription.medicines || prescription.medicines.length === 0) {
        content.innerHTML = '<p style="color: var(--text-muted);">No medicines could be clearly extracted from this prescription.</p>';
        return;
    }

    // Medicines Table
    const table = document.createElement('table');
    table.style.width = '100%';
    table.innerHTML = `
        <thead><tr>
            <th>Medicine</th>
            <th>Dosage</th>
            <th>Frequency</th>
            <th>Category</th>
        </tr></thead>
        <tbody id="medTableBody"></tbody>
    `;
    content.appendChild(table);
    const tbody = table.querySelector('#medTableBody');

    prescription.medicines.forEach(med => {
        const row = document.createElement('tr');
        row.innerHTML = `
            <td><strong>${med.name}</strong></td>
            <td>${med.dosage}</td>
            <td>${med.frequency}</td>
            <td style="color: var(--primary);">${med.category}</td>
        `;
        tbody.appendChild(row);
    });

    // Education per medicine
    const eduCard = document.getElementById('eduCard');
    eduCard.style.display = 'block';
    const eduContent = document.getElementById('eduContent');
    eduContent.innerHTML = '';

    prescription.medicines.forEach(med => {
        const div = document.createElement('div');
        div.className = 'edu-item';
        div.innerHTML = `
            <h4>${med.name} <span style="font-size:0.8rem; color: var(--text-muted); font-weight: normal;">(${med.category})</span></h4>
            <p><strong>What it's for:</strong> ${med.use}</p>
            <p><strong>Duration:</strong> ${med.duration}</p>
            <p><strong>Tip:</strong> ${med.tip}</p>
        `;
        eduContent.appendChild(div);
    });
}

// ===== CHART =====
let healthChart = null;
function renderChart(history) {
    const ctx = document.getElementById('healthChart').getContext('2d');
    if (healthChart) healthChart.destroy();
    if (!history || history.length === 0) return;

    healthChart = new Chart(ctx, {
        type: 'line',
        data: {
            labels: history.map(item => item.date),
            datasets: [{
                label: 'Test Value Trend',
                data: history.map(item => item.value),
                borderColor: '#0ea5e9',
                backgroundColor: 'rgba(14, 165, 233, 0.1)',
                tension: 0.4,
                fill: true
            }]
        },
        options: {
            responsive: true,
            plugins: { legend: { display: false } },
            scales: {
                y: { beginAtZero: false, grid: { color: 'rgba(255,255,255,0.05)' } },
                x: { grid: { display: false } }
            }
        }
    });
}

// ===== EXPLANATION & VOICE =====
window.explainSimply = function () {
    const summaryText = document.getElementById('summaryText').textContent;
    const reportType = document.getElementById('reportTypeLabel').textContent;

    let explanation = "";

    // Base explanation on the report type
    if (reportType.includes('Radiology')) {
        // Clean symbols for the simple text view
        explanation = "This is a radiology analysis. " + summaryText.replace(/[🔴🔍⚠️📋💡]/g, '').trim();
    } else if (reportType.includes('Prescription')) {
        explanation = summaryText;
    } else {
        // Blood Test logic
        explanation = "Your blood report shows " + (summaryText || "no major issues.");
        const abnormalItems = document.querySelectorAll('#abnormalList p');
        if (abnormalItems.length > 0) {
            explanation += ` You have ${abnormalItems.length} findings to discuss with a doctor.`;
        }
    }

    const explanationText = document.getElementById('simpleExplanationText');
    if (explanationText) {
        explanationText.textContent = explanation;
        explanationText.style.display = 'block';
        explanationText.scrollIntoView({ behavior: 'smooth' });
    }
};

window.readExplanation = function () {
    const simpleText = document.getElementById('simpleExplanationText').textContent;
    const summaryText = document.getElementById('summaryText').textContent;
    const listenBtn = document.getElementById('listenBtn');
    const pauseBtn = document.getElementById('pauseBtn');

    // Toggle behavior: if already speaking, Stop it
    if (window.speechSynthesis.speaking) {
        console.log("[Voice] Stopping speech...");
        window.speechSynthesis.cancel();
        listenBtn.innerHTML = '<i class="fas fa-volume-up"></i> Listen';
        if (pauseBtn) pauseBtn.style.display = 'none';
        return;
    }

    let textToRead = simpleText || summaryText;
    if (!textToRead) {
        alert("No text available to read. Please upload a report first.");
        return;
    }

    // Clean text
    textToRead = textToRead.replace(/[🔴🔍⚠️📋💡ℹ️🩸🔬💊]/g, '');
    textToRead = textToRead.replace(/\n+/g, ' ');

    console.log("[Voice] Starting speech synthesis...");
    window.speechSynthesis.cancel(); // Force clear

    setTimeout(() => {
        const utterance = new SpeechSynthesisUtterance(textToRead);
        utterance.rate = 0.9;

        // Load voices
        const voices = window.speechSynthesis.getVoices();
        const englishVoice = voices.find(v => v.lang.startsWith('en'));
        if (englishVoice) utterance.voice = englishVoice;

        utterance.onstart = () => {
            listenBtn.innerHTML = '<i class="fas fa-stop"></i> Stop';
            if (pauseBtn) {
                pauseBtn.style.display = 'inline-block';
                pauseBtn.innerHTML = '<i class="fas fa-pause"></i> Pause';
            }
        };

        utterance.onend = () => {
            listenBtn.innerHTML = '<i class="fas fa-volume-up"></i> Listen';
            if (pauseBtn) pauseBtn.style.display = 'none';
        };

        utterance.onerror = (event) => {
            console.error("[Voice] Speech synthesis error:", event);
            listenBtn.innerHTML = '<i class="fas fa-volume-up"></i> Listen';
            if (pauseBtn) pauseBtn.style.display = 'none';
        };

        window.speechSynthesis.speak(utterance);
    }, 100);
};

window.toggleSpeech = function () {
    const pauseBtn = document.getElementById('pauseBtn');
    if (window.speechSynthesis.speaking) {
        if (window.speechSynthesis.paused) {
            console.log("[Voice] Resuming...");
            window.speechSynthesis.resume();
            pauseBtn.innerHTML = '<i class="fas fa-pause"></i> Pause';
        } else {
            console.log("[Voice] Pausing...");
            window.speechSynthesis.pause();
            pauseBtn.innerHTML = '<i class="fas fa-play"></i> Resume';
        }
    }
};

window.downloadReport = function () {
    if (!currentReportId) {
        alert("Please select or upload a report first.");
        return;
    }
    window.location.href = `/api/reports/${currentReportId}/download`;
};

async function refreshReportList() {
    try {
        const response = await fetch('/api/reports');
        const data = await response.json();

        if (data.success) {
            const container = document.getElementById('reportsContainer');
            if (!container) return;

            if (data.reports.length === 0) {
                container.innerHTML = '<p style="color: var(--text-muted); margin-top: 1rem;">No reports found. Upload your first report to get started.</p>';
                return;
            }

            container.innerHTML = '';
            data.reports.forEach(report => {
                let icon = '💊 Prescription';
                if (report.report_type === 'blood_test') icon = '🩸 Blood Test';
                if (report.report_type === 'radiology') icon = '🔬 Radiology';

                const item = document.createElement('div');
                item.className = 'report-item';
                item.innerHTML = `
                    <div>
                        <strong>${icon}</strong>
                        <br>
                        <span style="font-size: 0.85rem; color: var(--text-muted);">${report.upload_date}</span>
                    </div>
                    <button class="btn" onclick="viewPastReport('${report._id}', '${report.report_type}')"
                        style="padding: 0.4rem 0.8rem; font-size: 0.85rem;">View Analysis</button>
                `;
                container.appendChild(item);
            });
        }
    } catch (err) {
        console.error("[Client] Failed to refresh report list:", err);
    }
}
