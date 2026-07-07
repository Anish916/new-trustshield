var stateRiskData = {
  'Arunachal Pradesh': {high: 7, medium: 9, low: 18},
  'Assam': {high: 25, medium: 14, low: 11},
  'Bihar': {high: 22, medium: 16, low: 8},
  'Chhattisgarh': {high: 9, medium: 19, low: 18},
  'Chandigarh': {high: 8, medium: 15, low: 14},
  'Delhi': {high: 28, medium: 18, low: 7},
  'Goa': {high: 6, medium: 9, low: 22},
  'Gujarat': {high: 20, medium: 15, low: 10},
  'Haryana': {high: 8, medium: 16, low: 13},
  'Himachal Pradesh': {high: 5, medium: 12, low: 20},
  'Jharkhand': {high: 19, medium: 14, low: 9},
  'Karnataka': {high: 23, medium: 17, low: 6},
  'Kerala': {high: 4, medium: 11, low: 22},
  'Madhya Pradesh': {high: 21, medium: 13, low: 11},
  'Maharashtra': {high: 26, medium: 19, low: 8},
  'Manipur': {high: 7, medium: 11, low: 18},
  'Meghalaya': {high: 6, medium: 14, low: 17},
  'Mizoram': {high: 5, medium: 9, low: 21},
  'Nagaland': {high: 8, medium: 10, low: 19},
  'Orissa': {high: 11, medium: 15, low: 18},
  'Puducherry': {high: 6, medium: 13, low: 18},
  'Punjab': {high: 10, medium: 14, low: 13},
  'Rajasthan': {high: 19, medium: 15, low: 9},
  'Sikkim': {high: 4, medium: 8, low: 22},
  'Tamil Nadu': {high: 22, medium: 16, low: 7},
  'Tripura': {high: 7, medium: 12, low: 18},
  'Uttar Pradesh': {high: 24, medium: 17, low: 9},
  'Uttaranchal': {high: 9, medium: 13, low: 14},
  'West Bengal': {high: 20, medium: 13, low: 10},
  'Lakshadweep': {high: 3, medium: 8, low: 21},
  'Jammu and Kashmir': {high: 12, medium: 13, low: 15},
  'Ladakh': {high: 5, medium: 9, low: 21},
  'Telangana': {high: 18, medium: 14, low: 12}
};

var userStateRiskData = {};

var riskGradeMeta = {
  high: {label: 'Very High Risk', color: '#ff160c', severity: 5},
  prone: {label: 'High Risk', color: '#ff3f00', severity: 4},
  medium: {label: 'Average Risk', color: '#ff9800', severity: 3},
  low: {label: 'Low Risk', color: '#9bc95a', severity: 2},
  veryLow: {label: 'Very Low Risk', color: '#3a8f3a', severity: 1}
};

var stateNameAliases = {
  'andaman and nicobar': 'Andaman and Nicobar Islands',
  'andaman and nicobar islands': 'Andaman and Nicobar Islands',
  'andhra pradesh': 'Andhra Pradesh',
  'arunachal pradesh': 'Arunachal Pradesh',
  'assam': 'Assam',
  'bihar': 'Bihar',
  'chandigarh': 'Chandigarh',
  'chhattisgarh': 'Chhattisgarh',
  'dadra and nagar haveli': 'Dadra and Nagar Haveli',
  'daman and diu': 'Daman and Diu',
  'delhi': 'Delhi',
  'nct of delhi': 'Delhi',
  'goa': 'Goa',
  'gujarat': 'Gujarat',
  'haryana': 'Haryana',
  'himachal pradesh': 'Himachal Pradesh',
  'jammu and kashmir': 'Jammu and Kashmir',
  'jharkhand': 'Jharkhand',
  'karnataka': 'Karnataka',
  'kerala': 'Kerala',
  'ladakh': 'Ladakh',
  'lakshadweep': 'Lakshadweep',
  'madhya pradesh': 'Madhya Pradesh',
  'maharashtra': 'Maharashtra',
  'manipur': 'Manipur',
  'meghalaya': 'Meghalaya',
  'mizoram': 'Mizoram',
  'nagaland': 'Nagaland',
  'odisha': 'Orissa',
  'orissa': 'Orissa',
  'puducherry': 'Puducherry',
  'pondicherry': 'Puducherry',
  'punjab': 'Punjab',
  'rajasthan': 'Rajasthan',
  'sikkim': 'Sikkim',
  'tamil nadu': 'Tamil Nadu',
  'telangana': 'Telangana',
  'tripura': 'Tripura',
  'uttar pradesh': 'Uttar Pradesh',
  'uttarakhand': 'Uttaranchal',
  'uttaranchal': 'Uttaranchal',
  'west bengal': 'West Bengal'
};

function normalizeStateName(stateName) {
  return String(stateName || '')
    .trim()
    .replace(/\s+/g, ' ')
    .toLowerCase();
}

function resolveMapStateName(stateName) {
  var normalized = normalizeStateName(stateName);
  if (!normalized) return '';
  return stateNameAliases[normalized] || stateName.trim();
}

function getRiskLevelFromScore(score) {
  var grade = getRiskGradeFromScore(score);
  if (!grade) return '';
  return grade.key;
}

function getNumericScore(score) {
  var value = String(score || '').trim().toLowerCase();
  if (!value) return null;
  
  // Check if it's numeric
  var numeric = Number(value.replace(/[^0-9.]/g, ''));
  if (Number.isFinite(numeric) && value.replace(/[^0-9.]/g, '') !== '') {
    return numeric;
  }

  // Text mappings to middle of each range
  if (value.indexOf('very low') !== -1) return 92;
  if (value.indexOf('low') !== -1) return 77;
  if (value.indexOf('average') !== -1 || value.indexOf('medium') !== -1 || value.indexOf('mid') !== -1) return 60;
  if (value.indexOf('very high') !== -1) return 20;
  if (value.indexOf('high') !== -1) return 42;
  if (value.indexOf('prone') !== -1) return 42;

  return null;
}

function getRiskGradeFromScore(score) {
  var numeric = typeof score === 'number' ? score : getNumericScore(score);
  if (numeric === null) return null;
  
  if (numeric >= 85) return {key: 'veryLow', meta: riskGradeMeta.veryLow};
  if (numeric >= 70) return {key: 'low', meta: riskGradeMeta.low};
  if (numeric >= 50) return {key: 'medium', meta: riskGradeMeta.medium};
  if (numeric >= 35) return {key: 'prone', meta: riskGradeMeta.prone};
  return {key: 'high', meta: riskGradeMeta.high};
}

function getDominantRiskColor(data) {
  if (!data) return '#CCCCCC';
  
  if (typeof data.averageScore === 'number') {
    return data.grade.meta.color;
  }
  
  if (data.dominantGradeKey && riskGradeMeta[data.dominantGradeKey]) {
    return riskGradeMeta[data.dominantGradeKey].color;
  }

  var high = data.high || 0;
  var prone = data.prone || 0;
  var medium = data.medium || 0;
  var low = data.low || 0;
  var veryLow = data.veryLow || 0;

  var max = Math.max(high, prone, medium, low, veryLow);
  if (max === 0) return '#CCCCCC';
  if (max === high) return riskGradeMeta.high.color;
  if (max === prone) return riskGradeMeta.prone.color;
  if (max === medium) return riskGradeMeta.medium.color;
  if (max === low) return riskGradeMeta.low.color;
  return riskGradeMeta.veryLow.color;
}

function getStateRiskData(stateName) {
  return userStateRiskData[stateName];
}

function applyStateRiskStyles() {
  var nodes = document.querySelectorAll(".map svg path, .map svg polygon, .map svg circle");
  nodes.forEach(function(el) {
    var name = el.getAttribute("name") || el.getAttribute("title") || el.id;
    var data = userStateRiskData[name];
    if (data) {
      var color = getDominantRiskColor(data);
      el.setAttribute('style', 'fill: ' + color + ' !important; stroke: ' + color + ' !important;');
      el.setAttribute('data-has-user-risk', 'true');
    } else {
      el.removeAttribute('style');
      el.removeAttribute('data-has-user-risk');
    }
  });
}

function buildTooltipRows(data) {
  if (typeof data.averageScore === 'number') {
    var avg = data.averageScore.toFixed(1);
    var label = data.grade.meta.label;
    var color = data.grade.meta.color;
    
    var html = '<div class="tooltip-row" style="margin-bottom: 8px; font-weight: bold; border-bottom: 1px solid #eee; padding-bottom: 6px;">' +
               '<span class="tooltip-label">State Average:</span>' +
               '<span class="tooltip-value" style="color: ' + color + ';">' + avg + ' (' + label + ')</span>' +
               '</div>';
               
    html += '<div class="tooltip-row"><span class="tooltip-label">Very High Risk:</span><span class="tooltip-value" style="color: ' + riskGradeMeta.high.color + ';">&bull; ' + (data.gradeCounts.high || 0) + '</span></div>' +
            '<div class="tooltip-row"><span class="tooltip-label">High Risk:</span><span class="tooltip-value" style="color: ' + riskGradeMeta.prone.color + ';">&bull; ' + (data.gradeCounts.prone || 0) + '</span></div>' +
            '<div class="tooltip-row"><span class="tooltip-label">Average Risk:</span><span class="tooltip-value" style="color: ' + riskGradeMeta.medium.color + ';">&bull; ' + (data.gradeCounts.medium || 0) + '</span></div>' +
            '<div class="tooltip-row"><span class="tooltip-label">Low Risk:</span><span class="tooltip-value" style="color: ' + riskGradeMeta.low.color + ';">&bull; ' + (data.gradeCounts.low || 0) + '</span></div>' +
            '<div class="tooltip-row"><span class="tooltip-label">Very Low Risk:</span><span class="tooltip-value" style="color: ' + riskGradeMeta.veryLow.color + ';">&bull; ' + (data.gradeCounts.veryLow || 0) + '</span></div>';
    return html;
  }

  return '<div class="tooltip-row"><span class="tooltip-label">Very High Risk:</span><span class="tooltip-value" style="color: #8B0000;">&bull; ' + (data.high || 0) + '</span></div>' +
         '<div class="tooltip-row"><span class="tooltip-label">Mid Risk:</span><span class="tooltip-value" style="color: #f4a83a;">&bull; ' + (data.medium || 0) + '</span></div>' +
         '<div class="tooltip-row"><span class="tooltip-label">Low Risk:</span><span class="tooltip-value" style="color: #4CAF50;">&bull; ' + (data.low || 0) + '</span></div>';
}

function getDominantGradeKey(gradeCounts) {
  return Object.keys(riskGradeMeta).reduce(function(worstKey, key) {
    if (!gradeCounts[key]) return worstKey;
    if (!worstKey) return key;
    return riskGradeMeta[key].severity > riskGradeMeta[worstKey].severity ? key : worstKey;
  }, '');
}

function showTooltip(e, stateName) {
  var data = getStateRiskData(stateName);
  var tooltip = document.getElementById('tooltip');
  var bgColor = data ? getDominantRiskColor(data) : '#475569';
  var mapDiv = document.querySelector('.map');
  var mapRect = mapDiv.getBoundingClientRect();
  var sourceNote = (data && userStateRiskData[stateName])
    ? '<div style="font-size:9px;color:#777;margin-top:6px;text-align:center;">Employee-entered target company risk</div>'
    : '';

  var tooltipHtml = '<div class="tooltip-title-box" style="background: ' + bgColor + ';">' + stateName + '</div>';
  if (data) {
    tooltipHtml += '<div class="tooltip-content">' +
      buildTooltipRows(data) +
      sourceNote +
      '</div>';
  }

  tooltip.innerHTML = tooltipHtml;
  tooltip.style.display = 'block';
  tooltip.style.left = (e.clientX - mapRect.left + 15) + 'px';
  tooltip.style.top = (e.clientY - mapRect.top - 10) + 'px';

  var nodes = document.querySelectorAll(".map svg path, .map svg polygon, .map svg circle");
  nodes.forEach(function(el) {
    var name = el.getAttribute("name") || el.getAttribute("title") || el.id;
    if (name === stateName) {
      var hoverColor = data ? bgColor : '#e2e8f0';
      el.setAttribute('style', 'fill: ' + hoverColor + ' !important; stroke: ' + hoverColor + ' !important;');
    }
  });
}

function hideTooltip() {
  var tooltip = document.getElementById('tooltip');
  if (tooltip) tooltip.style.display = 'none';
  applyStateRiskStyles();
}

function loadUserDashboardRiskData() {
  // Defaults to the logged-in user's own requests; admin embed view overrides
  // this with the selected client's endpoint via window.DASHBOARD_REQUESTS_URL.
  var requestsUrl = window.DASHBOARD_REQUESTS_URL || '/user-requests';
  return fetch(requestsUrl)
    .then(function(response) {
      if (!response.ok) throw new Error('Unable to load user requests');
      return response.json();
    })
    .then(function(requests) {
      var nextStateRiskData = {};
      var stateScores = {};
      var allCountryScores = [];

      requests.forEach(function(record) {
        var stateName = resolveMapStateName(record.state);
        var numeric = getNumericScore(record.risk_score);
        
        if (numeric !== null) {
          allCountryScores.push(numeric);
        }
        
        if (!stateName || numeric === null) return;

        if (!stateScores[stateName]) {
          stateScores[stateName] = [];
        }
        stateScores[stateName].push(numeric);
      });

      Object.keys(stateScores).forEach(function(stateName) {
        var scores = stateScores[stateName];
        var sum = scores.reduce(function(a, b) { return a + b; }, 0);
        var avg = sum / scores.length;
        var grade = getRiskGradeFromScore(avg);

        var gradeCounts = { high: 0, prone: 0, medium: 0, low: 0, veryLow: 0 };
        scores.forEach(function(score) {
          var g = getRiskGradeFromScore(score);
          if (g) {
            gradeCounts[g.key] += 1;
          }
        });

        nextStateRiskData[stateName] = {
          averageScore: avg,
          grade: grade,
          companyCount: scores.length,
          gradeCounts: gradeCounts,
          dominantGradeKey: grade ? grade.key : '',
          high: gradeCounts.high,
          prone: gradeCounts.prone,
          medium: gradeCounts.medium,
          low: gradeCounts.low,
          veryLow: gradeCounts.veryLow
        };
      });

      // Calculate country average risk score by taking the average of the risk (averageScore) of all states
      var stateKeys = Object.keys(nextStateRiskData);
      var countryAvg = null;
      var countryGrade = null;
      if (stateKeys.length > 0) {
        var stateSum = stateKeys.reduce(function(acc, key) {
          return acc + nextStateRiskData[key].averageScore;
        }, 0);
        countryAvg = stateSum / stateKeys.length;
        countryGrade = getRiskGradeFromScore(countryAvg);
      }

      // Update UI elements for Country Average
      var avgScoreEl = document.getElementById('country-avg-score');
      var avgLabelEl = document.getElementById('country-avg-label');
      var avgBarEl = document.getElementById('country-avg-color-bar');

      if (avgScoreEl && avgLabelEl) {
        if (countryAvg !== null && countryGrade) {
          avgScoreEl.innerText = countryAvg.toFixed(1);
          avgScoreEl.style.color = countryGrade.meta.color;
          avgLabelEl.innerText = countryGrade.meta.label;
          avgLabelEl.style.color = countryGrade.meta.color;
          if (avgBarEl) {
            avgBarEl.style.background = countryGrade.meta.color;
          }
        } else {
          avgScoreEl.innerText = '--';
          avgScoreEl.style.color = '#0f172a';
          avgLabelEl.innerText = '--';
          avgLabelEl.style.color = '#64748b';
          if (avgBarEl) {
            avgBarEl.style.background = '#cbd5e1';
          }
        }
      }

      userStateRiskData = nextStateRiskData;
      window.dashboardRequests = requests;
      applyStateRiskStyles();
      renderRiskScoreTable(requests);
      renderLegalEntitiesTable(requests);
      renderBusinessAgeDistribution(requests);
      renderPortfolioHealth(requests);
      renderRiskScoreDistribution(requests);
      renderRiskDistributionList(requests);
      updateBpmInsight(requests);

      // Populate year dropdown
      populateYearDropdown(requests);
    })
    .catch(function(error) {
      console.warn('Could not load dashboard risk map data', error);
      
      var avgScoreEl = document.getElementById('country-avg-score');
      var avgLabelEl = document.getElementById('country-avg-label');
      var avgBarEl = document.getElementById('country-avg-color-bar');
      if (avgScoreEl && avgLabelEl) {
        avgScoreEl.innerText = '--';
        avgLabelEl.innerText = '--';
        if (avgBarEl) avgBarEl.style.background = '#cbd5e1';
      }

      renderRiskScoreTable([]);
      renderLegalEntitiesTable([]);
      renderBusinessAgeDistribution([]);
    });
}

function getRecordYear(r) {
  var ry = String(r.report_year || '').trim();
  if (ry) {
    var parsed = parseInt(ry, 10);
    if (!isNaN(parsed) && parsed >= 2000 && parsed <= 2099) return parsed;
  }
  var dt = r.created_at || '';
  if (dt) {
    var yr = new Date(dt).getFullYear();
    if (!isNaN(yr)) return yr;
  }
  return null;
}

function populateYearDropdown(requests) {
  var yearSelect = document.getElementById('map-year-filter');
  if (!yearSelect) return;

  var years = {};
  requests.forEach(function(r) {
    var yr = getRecordYear(r);
    if (yr !== null) years[yr] = true;
  });

  var sortedYears = Object.keys(years).sort(function(a, b) { return b - a; });

  // Keep "All Years" as first option, add years
  yearSelect.innerHTML = '<option value="all">All Years</option>';
  sortedYears.forEach(function(yr) {
    var opt = document.createElement('option');
    opt.value = yr;
    opt.textContent = yr;
    yearSelect.appendChild(opt);
  });

  yearSelect.addEventListener('change', function() {
    rebuildDashboardForYear(this.value);
  });
}

function rebuildDashboardForYear(selectedYear) {
  var allRequests = window.dashboardRequests || [];
  var filtered;

  if (selectedYear === 'all') {
    filtered = allRequests;
  } else {
    var yr = parseInt(selectedYear, 10);
    filtered = allRequests.filter(function(r) {
      return getRecordYear(r) === yr;
    });
  }

  // Rebuild state risk data from filtered requests
  var nextStateRiskData = {};
  var stateScores = {};
  var allCountryScores = [];

  filtered.forEach(function(record) {
    var stateName = resolveMapStateName(record.state);
    var numeric = getNumericScore(record.risk_score);
    
    if (numeric !== null) {
      allCountryScores.push(numeric);
    }
    
    if (!stateName || numeric === null) return;

    if (!stateScores[stateName]) {
      stateScores[stateName] = [];
    }
    stateScores[stateName].push(numeric);
  });

  Object.keys(stateScores).forEach(function(stateName) {
    var scores = stateScores[stateName];
    var sum = scores.reduce(function(a, b) { return a + b; }, 0);
    var avg = sum / scores.length;
    var grade = getRiskGradeFromScore(avg);

    var gradeCounts = { high: 0, prone: 0, medium: 0, low: 0, veryLow: 0 };
    scores.forEach(function(score) {
      var g = getRiskGradeFromScore(score);
      if (g) gradeCounts[g.key] += 1;
    });

    nextStateRiskData[stateName] = {
      averageScore: avg,
      grade: grade,
      companyCount: scores.length,
      gradeCounts: gradeCounts,
      dominantGradeKey: grade ? grade.key : '',
      high: gradeCounts.high,
      prone: gradeCounts.prone,
      medium: gradeCounts.medium,
      low: gradeCounts.low,
      veryLow: gradeCounts.veryLow
    };
  });

  // Update country average by taking the average of the risk (averageScore) of all states
  var stateKeys = Object.keys(nextStateRiskData);
  var countryAvg = null;
  var countryGrade = null;
  if (stateKeys.length > 0) {
    var stateSum = stateKeys.reduce(function(acc, key) {
      return acc + nextStateRiskData[key].averageScore;
    }, 0);
    countryAvg = stateSum / stateKeys.length;
    countryGrade = getRiskGradeFromScore(countryAvg);
  }

  var avgScoreEl = document.getElementById('country-avg-score');
  var avgLabelEl = document.getElementById('country-avg-label');
  var avgBarEl = document.getElementById('country-avg-color-bar');

  if (avgScoreEl && avgLabelEl) {
    if (countryAvg !== null && countryGrade) {
      avgScoreEl.innerText = countryAvg.toFixed(1);
      avgScoreEl.style.color = countryGrade.meta.color;
      avgLabelEl.innerText = countryGrade.meta.label;
      avgLabelEl.style.color = countryGrade.meta.color;
      if (avgBarEl) avgBarEl.style.background = countryGrade.meta.color;
    } else {
      avgScoreEl.innerText = '--';
      avgScoreEl.style.color = '#0f172a';
      avgLabelEl.innerText = '--';
      avgLabelEl.style.color = '#64748b';
      if (avgBarEl) avgBarEl.style.background = '#cbd5e1';
    }
  }

  userStateRiskData = nextStateRiskData;
  applyStateRiskStyles();
  renderRiskScoreTable(filtered);
  renderLegalEntitiesTable(filtered);
  renderBusinessAgeDistribution(filtered);
  renderPortfolioHealth(filtered);
  renderRiskScoreDistribution(filtered);
  renderRiskDistributionList(filtered);
  updateBpmInsight(filtered);
}

function renderRiskScoreDistribution(requests) {
  var countGreen = 0;
  var countGold = 0;
  var countOrange = 0;
  var countRed = 0;

  requests.forEach(function(record) {
    var numeric = getNumericScore(record.risk_score);
    if (numeric === null) return;

    if (numeric >= 70) {
      countGreen++;
    } else if (numeric >= 50) {
      countGold++;
    } else if (numeric >= 35) {
      countOrange++;
    } else {
      countRed++;
    }
  });

  var greenEl = document.getElementById('risk-dist-count-green');
  var goldEl = document.getElementById('risk-dist-count-gold');
  var orangeEl = document.getElementById('risk-dist-count-orange');
  var redEl = document.getElementById('risk-dist-count-red');

  if (greenEl) greenEl.textContent = countGreen;
  if (goldEl) goldEl.textContent = countGold;
  if (orangeEl) orangeEl.textContent = countOrange;
  if (redEl) redEl.textContent = countRed;

  // Make the mountain path dynamic
  var maxCount = Math.max(countRed, countOrange, countGold, countGreen, 1);
  var mountainPath = document.getElementById('dynamic-mountain-path');
  if (mountainPath) {
    // Height calculation (200 is baseline, 20 is max height)
    // h = 200 - (count / maxCount * 180)
    var h1 = 200 - ((countRed / maxCount) * 150);     // Red (left)
    var h2 = 200 - ((countOrange / maxCount) * 170);  // Orange (mid-left)
    var h3 = 200 - ((countGold / maxCount) * 170);    // Gold (mid-right)
    var h4 = 200 - ((countGreen / maxCount) * 150);   // Green (right)

    // Ensure they don't clip at exactly 200 if they have 0 count (keep a minimal bump)
    if (countRed === 0) h1 = 195;
    if (countOrange === 0) h2 = 195;
    if (countGold === 0) h3 = 195;
    if (countGreen === 0) h4 = 195;

    // Build cubic bezier path string
    // P1=(145, h1), P2=(345, h2), P3=(482, h3), P4=(682, h4)
    var d = 'M 0,200 ' +
            'C 50,200 95,' + h1 + ' 145,' + h1 + ' ' +
            'C 245,' + h1 + ' 245,' + h2 + ' 345,' + h2 + ' ' +
            'C 410,' + h2 + ' 415,' + h3 + ' 482,' + h3 + ' ' +
            'C 582,' + h3 + ' 582,' + h4 + ' 682,' + h4 + ' ' +
            'C 730,' + h4 + ' 760,200 800,200 L 800,220 L 0,220 Z';
    
    mountainPath.setAttribute('d', d);

    // Update text Y positions to float slightly above the curve
    if (redEl) redEl.setAttribute('y', h1 - 10);
    if (orangeEl) orangeEl.setAttribute('y', h2 - 10);
    if (goldEl) goldEl.setAttribute('y', h3 - 10);
    if (greenEl) greenEl.setAttribute('y', h4 - 10);
  }
}

function getMatrixCellHtml(val, colorHex) {
  if (val <= 0) {
    return '<td class="esr-matrix-empty">&ndash;</td>';
  }
  
  // Convert hex color to rgb
  var r = parseInt(colorHex.slice(1, 3), 16);
  var g = parseInt(colorHex.slice(3, 5), 16);
  var b = parseInt(colorHex.slice(5, 7), 16);
  
  var alpha = 0.12;
  if (val >= 50) alpha = 0.55;
  else if (val >= 30) alpha = 0.35;
  else if (val >= 15) alpha = 0.22;
  
  var textColor = alpha >= 0.5 ? '#fff' : '#1a1f2b';
  var bg = 'rgba(' + r + ',' + g + ',' + b + ',' + alpha + ')';
  
  return '<td style="background:' + bg + ';color:' + textColor + ';">' + val.toFixed(2) + '%</td>';
}

function renderRiskDistributionList(requests) {
  var listEl = document.getElementById('risk-distribution-list');
  if (!listEl) return;

  var counts = { high: 0, prone: 0, medium: 0, low: 0, veryLow: 0 };
  var total = 0;

  requests.forEach(function(r) {
    var grade = getRiskGradeFromScore(r.risk_score);
    if (grade) {
      counts[grade.key]++;
      total++;
    }
  });

  var html = '';
  var keys = ['high', 'prone', 'medium', 'low', 'veryLow'];
  keys.forEach(function(key) {
    var count = counts[key];
    var pct = total > 0 ? ((count / total) * 100).toFixed(1) + '%' : '0%';
    var meta = riskGradeMeta[key];
    
    html += '<div class="bpm-risk-item">' +
      '<span class="bpm-risk-item-dot" style="background:' + meta.color + ';"></span>' +
      '<span class="bpm-risk-item-label">' + meta.label + '</span>' +
      '<span class="bpm-risk-item-value">' + count + ' (' + pct + ')</span>' +
      '</div>';
  });

  listEl.innerHTML = html;
}

function updateBpmInsight(requests) {
  var insightEl = document.getElementById('bpm-insight-body');
  if (!insightEl) return;
  
  var total = 0;
  var highCount = 0;
  var proneCount = 0;
  
  requests.forEach(function(r) {
    var grade = getRiskGradeFromScore(r.risk_score);
    if (grade) {
      total++;
      if (grade.key === 'high') highCount++;
      if (grade.key === 'prone') proneCount++;
    }
  });
  
  if (total === 0) {
    insightEl.innerText = 'No risk data available for the selected year range.';
    return;
  }
  
  var highPct = ((highCount / total) * 100).toFixed(1);
  var pronePct = ((proneCount / total) * 100).toFixed(1);
  
  if (highCount > 0) {
    insightEl.innerText = 'Very high risk entities constitute ' + highPct + '% of the portfolio. Immediate terms restructuring is recommended for these accounts.';
  } else if (proneCount > 0) {
    insightEl.innerText = 'High risk entities constitute ' + pronePct + '% of the portfolio. Continuous monitoring is recommended.';
  } else {
    insightEl.innerText = 'Portfolio is performing within stable benchmarks. Standard monitoring protocols apply.';
  }
}

function renderBusinessAgeDistribution(requests) {
  var chartContainer = document.getElementById('businessAgeBarChart');
  var tableBody = document.getElementById('businessAgeRiskTableBody');
  if (!chartContainer || !tableBody) return;

  var buckets = [
    { label: '0 - 10 yrs', min: 0, max: 10, key: '0-10' },
    { label: '10 - 20 yrs', min: 10, max: 20, key: '10-20' },
    { label: '20 - 30 yrs', min: 20, max: 30, key: '20-30' },
    { label: '30 - 40 yrs', min: 30, max: 40, key: '30-40' },
    { label: '> 40 yrs', min: 40, max: 999, key: '40+' }
  ];

  var riskKeys = ['veryLow', 'low', 'medium', 'prone', 'high']; // Order from top to bottom in bar
  var distribution = {};
  buckets.forEach(function(b) {
    distribution[b.key] = { total: 0, grades: { high: 0, prone: 0, medium: 0, low: 0, veryLow: 0 } };
  });

  requests.forEach(function(record) {
    var age = parseInt(String(record.business_age || '').replace(/[^0-9]/g, ''));
    if (isNaN(age)) return;

    var grade = getRiskGradeFromScore(record.risk_score);
    if (!grade) return;

    var bucket = buckets.find(function(b) { return age >= b.min && age < b.max; });
    if (bucket) {
      distribution[bucket.key].total++;
      distribution[bucket.key].grades[grade.key]++;
    }
  });

  // Render Bars
  var chartHtml = '';
  buckets.forEach(function(b) {
    var data = distribution[b.key];
    var barHeight = 140; // Max height in px
    var maxCount = Math.max.apply(Math, buckets.map(function(bk) { return distribution[b.key].total; })) || 1;
    // Actually we want a fixed scale or relative? Let's use relative to total or some reasonable max.
    // For now, let's just use 140px as 100% of some max like 30 or similar if it's small data.
    // Better: find global max of total counts.
    var globalMax = Math.max.apply(Math, buckets.map(function(bk) { return distribution[bk.key].total; }));
    if (globalMax < 10) globalMax = 10;

    var totalHeight = (data.total / globalMax) * barHeight;

    chartHtml += '<div style="display:flex;flex-direction:column;align-items:center;gap:4px;">' +
      '<span style="font-size:12px;font-weight:700;">' + (data.total || '') + '</span>' +
      '<div style="width:44px;display:flex;flex-direction:column;height:' + barHeight + 'px;justify-content:flex-end;">';

    riskKeys.forEach(function(rk) {
      var count = data.grades[rk];
      if (count > 0) {
        var h = (count / data.total) * totalHeight;
        var meta = riskGradeMeta[rk];
        var textColor = (rk === 'medium' || rk === 'low' || rk === 'veryLow') ? '#333' : '#fff';
        chartHtml += '<div style="background:' + meta.color + ';height:' + h + 'px;display:flex;align-items:center;justify-content:center;color:' + textColor + ';font-size:10px;font-weight:700;">' + count + '</div>';
      }
    });

    chartHtml += '</div>' +
      '<span style="font-size:10px;font-weight:600;text-align:center;margin-top:4px;">' + escapeHtml(b.label) + '</span>' +
      '</div>';
  });
  chartContainer.innerHTML = chartHtml;

  // Render Table
  var tableHtml = '';
  var displayOrder = [
    {key: 'high', label: 'Very High Risk'},
    {key: 'prone', label: 'High Risk'},
    {key: 'medium', label: 'Average Risk'},
    {key: 'low', label: 'Low Risk'},
    {key: 'veryLow', label: 'Very Low Risk'}
  ];

  displayOrder.forEach(function(rk, idx) {
    var bg = (idx % 2 !== 0) ? 'background:#fafafa;' : '';
    tableHtml += '<tr style="border-bottom:1px solid #eee;' + bg + '">' +
      '<td style="padding:8px 10px;font-weight:400;">' + rk.label + '</td>';
    
    buckets.forEach(function(b) {
      var data = distribution[b.key];
      var val = 0;
      if (data.total > 0) {
        val = (data.grades[rk.key] / data.total) * 100;
      }
      var colorHex = riskGradeMeta[rk.key].color;
      tableHtml += getMatrixCellHtml(val, colorHex);
    });
    tableHtml += '</tr>';
  });
  tableBody.innerHTML = tableHtml;
}

/* ── Supplier Portfolio Health (dynamic ring chart by industry) ── */
function renderPortfolioHealth(requests) {
  var svgWrap = document.getElementById('portfolioHealthSvgWrap');
  var legendWrap = document.getElementById('portfolioHealthLegend');
  var summaryTextEl = document.getElementById('riskIntelligenceSummaryText');
  var summaryTagsEl = document.getElementById('riskIntelligenceSummaryTags');
  if (!svgWrap || !legendWrap) return;

  // ── 1. Aggregate by industry_sector ──
  var ALL_SECTORS = [
    'Private Limited & Limited Company',
    'Union Government/State Government',
    'Financial Institution',
    'Proprietorship',
    'Partnership Firm',
    'Others'
  ];

  var industryMap = {};
  ALL_SECTORS.forEach(function(s) {
    industryMap[s] = { count: 0, totalScore: 0 };
  });

  requests.forEach(function(record) {
    var sector = String(record.industry_sector || '').trim();
    if (!sector) return;

    // Normalize the sector name using the existing function
    var normalized = normalizeLegalConstitution(sector);
    if (!normalized) return;

    var numeric = getNumericScore(record.risk_score);
    if (numeric === null) return;

    if (!industryMap[normalized]) {
      industryMap[normalized] = { count: 0, totalScore: 0 };
    }
    industryMap[normalized].count++;
    industryMap[normalized].totalScore += numeric;
  });

  // ── 2. Sort by count (descending) and pick all industries ──
  var industries = Object.keys(industryMap).map(function(name) {
    var d = industryMap[name];
    var avgScore = d.count > 0 ? (d.totalScore / d.count) : 0;
    // Health = risk_score directly (higher score = healthier/lower risk)
    // Clamp between 0 and 100
    var health = Math.min(100, Math.max(0, Math.round(avgScore)));
    return { name: name, count: d.count, health: health };
  });

  industries.sort(function(a, b) { return b.count - a.count; });

  // Show all industries (there are 6 standard ones)
  var topIndustries = industries;

  // ── 4. Color palette (sorted healthiest to riskiest) ──
  var colorPalette = [
    '#2e8b2e',  // green  — healthiest
    '#3a8fba',  // blue
    '#8b5cf6',  // purple
    '#d4a800',  // gold
    '#e07020',  // orange
    '#e03030'   // red    — riskiest
  ];

  // Assign colors based on health ranking (highest health = green)
  var sorted = topIndustries.slice().sort(function(a, b) { return b.health - a.health; });
  var colorMap = {};
  sorted.forEach(function(ind, i) {
    colorMap[ind.name] = colorPalette[Math.min(i, colorPalette.length - 1)];
  });

  // ── 5. Compute overall health ──
  var totalCount = 0;
  var weightedSum = 0;
  topIndustries.forEach(function(ind) {
    totalCount += ind.count;
    weightedSum += ind.health * ind.count;
  });
  var overallHealth = totalCount > 0 ? Math.round(weightedSum / totalCount) : 0;

  // ── 6. Build Horizontal Bar Chart (Replacing SVG Ring) ──
  var healthColor = '#e03030'; // red
  if (overallHealth >= 75) healthColor = '#2e8b2e';       // green
  else if (overallHealth >= 60) healthColor = '#3a8fba';  // blue
  else if (overallHealth >= 45) healthColor = '#d4a800';   // gold
  else if (overallHealth >= 30) healthColor = '#e07020';   // orange

  var chartHtml = '<div style="width: 100%; min-width: 280px; display: flex; flex-direction: column; gap: 14px;">';
  
  topIndustries.forEach(function(ind) {
    var color = colorMap[ind.name];
    chartHtml += '<div style="display: flex; flex-direction: column; gap: 6px;">' +
      '<div style="display: flex; justify-content: space-between; align-items: center; font-size: 13px; font-weight: 600; color: #374151;">' +
        '<span>' + escapeHtml(ind.name) + ' <small style="color:#9ca3af; font-weight:400;">(' + ind.count + ')</small></span>' +
        '<span style="color: ' + color + '; font-weight: 700;">' + ind.health + '%</span>' +
      '</div>' +
      '<div style="width: 100%; height: 8px; background: #f1f5f9; border-radius: 99px; overflow: hidden;">' +
        '<div style="height: 100%; width: ' + ind.health + '%; background: ' + color + '; border-radius: 99px; transition: width 1s ease-out;"></div>' +
      '</div>' +
    '</div>';
  });

  // Overall Health Summary
  chartHtml += '<div style="margin-top: 20px; text-align: center; padding-top: 16px; border-top: 1px solid #f1f5f9;">' +
    '<div style="font-size: 12px; font-weight: 700; color: #6b7280; text-transform: uppercase; letter-spacing: 0.05em; margin-bottom: 4px;">Overall Portfolio Health</div>' +
    '<div style="font-size: 32px; font-weight: 800; color: ' + healthColor + ';">' + overallHealth + '%</div>' +
  '</div>';
  chartHtml += '</div>';

  svgWrap.innerHTML = chartHtml;
  svgWrap.style.flex = '1';

  // ── 7. Clear old legend ──
  legendWrap.innerHTML = '';
  legendWrap.style.display = 'none';

  // ── 8. Update Risk Intelligence Summary ──
  if (summaryTextEl) {
    if (totalCount === 0) {
      summaryTextEl.textContent = 'No data available yet. Submit requests to see your portfolio intelligence summary.';
      if (summaryTagsEl) summaryTagsEl.innerHTML = '';
    } else {
      var topInd = topIndustries.slice().sort(function(a,b){return b.count - a.count;})[0];
      var lowestHealth = sorted.slice().reverse().find(function(i) { return i.count > 0; }) || sorted[sorted.length - 1];
      var summaryParts = [];
      summaryParts.push('The most requested industry is "' + topInd.name + '" with ' + topInd.count + ' entities and a health score of ' + topInd.health + '%.');
      
      var activeIndustries = topIndustries.filter(function(i) { return i.count > 0; }).length;
      if (activeIndustries > 1) {
        summaryParts.push('Your portfolio spans ' + activeIndustries + ' major industry categories.');
      }
      if (lowestHealth && lowestHealth.name !== topInd.name && lowestHealth.count > 0) {
        summaryParts.push('"' + lowestHealth.name + '" requires the closest attention at ' + lowestHealth.health + '% health.');
      }
      summaryParts.push('Overall portfolio health stands at ' + overallHealth + '%.');
      
      summaryTextEl.textContent = summaryParts.join(' ');

      if (summaryTagsEl) {
        summaryTagsEl.innerHTML = 
          '<span style="background: #eef2ff; color: #4f46e5; padding: 4px 8px; border-radius: 4px; font-size: 11px; font-weight: 600;">' + activeIndustries + ' SECTORS</span>' +
          '<span style="background: #fdf2f8; color: #db2777; padding: 4px 8px; border-radius: 4px; font-size: 11px; font-weight: 600;">TOP: ' + (topInd.name.length > 12 ? topInd.name.substring(0,12) + '...' : topInd.name).toUpperCase() + '</span>';
      }
    }
  }
}

function normalizeLegalConstitution(sector) {
  if (!sector) return '';
  var s = sector.trim().toLowerCase();
  
  if (s === 'private limited & limited company' || 
      s.includes('private limited') || 
      s.includes('public limited') || 
      s.includes('limited company') ||
      s.includes('limited foreign company')) {
    return 'Private Limited & Limited Company';
  }
  
  if (s === 'union government/state government' || 
      s.includes('government company') || 
      s.includes('union government') || 
      s.includes('state government')) {
    return 'Union Government/State Government';
  }
  
  if (s === 'financial institution' || s.includes('financial')) {
    return 'Financial Institution';
  }
  
  if (s === 'proprietorship' || s.includes('proprietor')) {
    return 'Proprietorship';
  }
  
  if (s === 'partnership firm' || s.includes('partnership')) {
    return 'Partnership Firm';
  }
  
  return 'Others';
}

function renderLegalEntitiesTable(requests) {
  var tableBody = document.getElementById('legal-entities-table-body');
  if (!tableBody) return;

  var sectorCounts = {};
  var totalCount = 0;

  requests.forEach(function(record) {
    var sector = String(record.industry_sector || '').trim();
    if (sector) {
      var normalized = normalizeLegalConstitution(sector);
      if (normalized) {
        sectorCounts[normalized] = (sectorCounts[normalized] || 0) + 1;
        totalCount++;
      }
    }
  });

  var allSectors = [
    "Private Limited & Limited Company",
    "Union Government/State Government",
    "Financial Institution",
    "Proprietorship",
    "Partnership Firm",
    "Others"
  ];

  var html = '';
  allSectors.forEach(function(sector, index) {
    var count = sectorCounts[sector] || '';
    var bgStyle = (index % 2 !== 0) ? 'background:#fafafa;' : '';
    var borderStyle = (index === allSectors.length - 1) ? '' : 'border-bottom:1px solid #eee;';
    html += '<tr style="' + borderStyle + bgStyle + '">' +
      '<td style="padding:9px 12px;font-weight:400;">' + escapeHtml(sector) + '</td>' +
      '<td style="padding:9px 12px;text-align:center;"></td>' +
      '<td style="padding:9px 12px;text-align:center;">' + count + '</td>' +
    '</tr>';
  });

  html += '<tr style="background:#fff3f3;border-top:2px solid #FF4444;">' +
    '<td style="padding:9px 12px;font-weight:400;color:#FF4444;font-size:13px;font-weight:bold;">Total</td>' +
    '<td style="padding:9px 12px;text-align:center;"></td>' +
    '<td style="padding:9px 12px;text-align:center;font-weight:700;color:#FF4444;font-size:14px;">' + (totalCount || '') + '</td>' +
  '</tr>';

  tableBody.innerHTML = html;
}

function setupMap() {
  var nodes = document.querySelectorAll(".map svg path, .map svg polygon, .map svg circle");
  nodes.forEach(function(el) {
    var stateName = el.getAttribute("name") || el.getAttribute("title") || el.id;

    el.addEventListener("mousemove", function(e) {
      showTooltip(e, stateName);
    });

    el.addEventListener("mouseleave", hideTooltip);

    el.addEventListener("click", function() {
      nodes.forEach(function(x) {
        x.classList.remove("active-state");
      });
      el.classList.add("active-state");
      var selectedStateEl = document.getElementById("selectedState");
      if (!selectedStateEl) return;

      var data = getStateRiskData(stateName);
      if (data) {
        if (typeof data.averageScore === 'number') {
          selectedStateEl.innerText = stateName + ' - Avg Score: ' + data.averageScore.toFixed(1) + ' (' + data.grade.meta.label + ')';
        } else {
          selectedStateEl.innerText = stateName + ' - High: ' + (data.high || 0) + ' | Mid: ' + (data.medium || 0) + ' | Low: ' + (data.low || 0);
        }
      } else {
        selectedStateEl.innerText = stateName || "State Selected";
      }
    });
  });
  applyStateRiskStyles();
}

function buildRiskScoreCell(record, year) {
  var score = String(record.risk_score || '').trim();
  if (!score) return '<td style="text-align:center;color:#aaa;">Pending</td>';

  var grade = getRiskGradeFromScore(score);
  var meta = grade ? grade.meta : {label: 'Risk', color: '#888'};
  
  var reqId = record.request_id || record.id || 'REQ-000';
  
  return '<td style="background:' + meta.color + ';text-align:center;padding:0;">' +
    '<a href="javascript:void(0);" onclick="openReportModal(\'' + escapeHtml(reqId) + '\', \'' + year + '\')" style="color:#fff;font-weight:700;text-decoration:none;display:block;padding:12px 10px;width:100%;height:100%;">' +
    escapeHtml(score) +
    '</a>' +
    '</td>';
}

function escapeHtml(value) {
  return String(value || '').replace(/[&<>"']/g, function(char) {
    return {'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}[char];
  });
}

function openReportModal(reqId, year) {
  document.body.style.overflow = 'hidden';
  var record = (window.dashboardRequests || []).find(function(r) {
    return (r.request_id || r.id) === reqId;
  });

  var company = record ? (record.target || record.target_company_code || 'Target Company') : 'Target Company';
  var score = record ? String(record.risk_score || '').trim() : '50';
  var grade = getRiskGradeFromScore(score);
  var meta = grade ? grade.meta : {label: 'Average Risk', color: '#ff9800'};

  var descriptions = {
    high: "Critical risk score. Significant default probability detected. Restructure terms immediately.",
    prone: "Elevated risk elements. Prone to financial or operational distress. Monitor closely.",
    medium: "Stable but moderate risk profile. Performing within normal industry benchmarks.",
    low: "Strong credit profile. Minimal risk detected. Highly recommended partner.",
    veryLow: "Exceptional operational and credit strength. Almost zero probability of default."
  };
  var desc = grade ? (descriptions[grade.key] || '') : 'Stable but moderate risk profile.';

  // Update DOM elements
  var modalTitleEl = document.getElementById('modalTitle');
  var modalSubtitleEl = document.getElementById('modalSubtitle');
  var modalScoreEl = document.getElementById('modalScore');
  var modalBadgeEl = document.getElementById('modalBadge');
  var modalRiskLabelEl = document.getElementById('modalRiskLabel');
  var modalRiskDescEl = document.getElementById('modalRiskDesc');
  var modalYearEl = document.getElementById('modalYear');
  var modalCompanyEl = document.getElementById('modalCompany');
  var modalRiskBadgeEl = document.getElementById('modalRiskBadge');
  var modalFileDetailsEl = document.getElementById('modalFileDetails');

  if (modalTitleEl) modalTitleEl.innerText = "Customer Risk Report";
  if (modalSubtitleEl) modalSubtitleEl.innerText = "Request ID: " + reqId;
  if (modalScoreEl) modalScoreEl.innerText = score;
  if (modalBadgeEl) {
    modalBadgeEl.style.background = meta.color;
    modalBadgeEl.style.color = '#fff';
  }
  if (modalRiskLabelEl) modalRiskLabelEl.innerText = meta.label;
  if (modalRiskDescEl) modalRiskDescEl.innerText = desc;
  if (modalYearEl) modalYearEl.innerText = year;
  if (modalCompanyEl) modalCompanyEl.innerText = company;
  if (modalRiskBadgeEl) {
    modalRiskBadgeEl.innerText = meta.label;
    modalRiskBadgeEl.style.color = meta.color;
  }

  // Build File Details
  if (modalFileDetailsEl) {
    var fileDetailsHtml = '';
    if (record && record.report_file) {
      var fileName = record.report_file;
      var fileExt = fileName.split('.').pop().toLowerCase();
      var tagColor = '#475569';
      var tagLabel = fileExt.toUpperCase();
      
      if (fileExt === 'pdf') { tagColor = '#ef4444'; }
      else if (['png', 'jpg', 'jpeg', 'svg'].indexOf(fileExt) !== -1) { tagColor = '#ef4444'; }
      else if (['xlsx', 'xls', 'csv'].indexOf(fileExt) !== -1) { tagColor = '#10b981'; }

      var downloadUrl = record.report_url || ('/reports-download/' + fileName);

      fileDetailsHtml = 
        '<div style="text-align:left;display:flex;align-items:center;gap:12px;background:#f8fafc;border:1px solid #e2e8f0;border-radius:10px;padding:12px 16px;margin-bottom:12px;">' +
          '<div style="display:flex;align-items:center;justify-content:center;background:' + tagColor + ';color:#fff;font-size:10px;font-weight:800;width:40px;height:40px;border-radius:8px;flex-shrink:0;box-shadow:0 2px 4px rgba(0,0,0,0.05);">' + tagLabel + '</div>' +
          '<div style="flex:1;min-width:0;">' +
            '<div style="font-weight:600;color:#0f172a;font-size:13.5px;word-break:break-all;">' + escapeHtml(fileName) + '</div>' +
            '<div style="font-size:12px;color:#64748b;margin-top:2px;">Format: ' + tagLabel + ' Document | Size: ~1.4 MB</div>' +
          '</div>' +
        '</div>' +
        '<a href="' + downloadUrl + '" download style="display:flex;align-items:center;justify-content:center;background:linear-gradient(135deg, #ef4444, #dc2626);color:#fff;text-decoration:none;border-radius:8px;padding:12px;font-size:13.5px;font-weight:600;width:100%;box-sizing:border-box;box-shadow:0 4px 6px -1px rgba(239,68,68,0.2);transition:all 0.2s;" onmouseover="this.style.background=\'#dc2626\'" onmouseout="this.style.background=\'linear-gradient(135deg, #ef4444, #dc2626)\'">' +
          'Download Full Report' +
        '</a>';
    } else {
      var csvData = 'Field,Value\n' +
        'Request ID,' + reqId + '\n' +
        'Company,' + company + '\n' +
        'Year,' + year + '\n' +
        'Risk Score,' + score + '\n' +
        'Risk Level,' + meta.label + '\n';
        
      var blob = new Blob([csvData], { type: 'text/csv;charset=utf-8;' });
      var blobUrl = URL.createObjectURL(blob);
      var fallbackFileName = 'Risk_Report_Summary_' + reqId + '.csv';

      fileDetailsHtml = 
        '<div style="text-align:left;background:#fff;border:1px solid #e2e8f0;border-radius:10px;padding:16px;margin-bottom:12px;box-shadow:inset 0 2px 4px rgba(0,0,0,0.02);">' +
          '<div style="font-weight:600;color:#475569;font-size:13px;text-align:center;display:flex;align-items:center;justify-content:center;gap:6px;">' +
            '<span style="display:inline-block;width:8px;height:8px;background:#f59e0b;border-radius:50%;"></span>' +
            'PDF Report Generating' +
          '</div>' +
          '<div style="color:#64748b;font-size:12px;text-align:center;margin-top:6px;line-height:1.4;">The detailed PDF report is being compiled by our risk analysts. You can download the risk summary below.</div>' +
        '</div>' +
        '<a href="' + blobUrl + '" download="' + fallbackFileName + '" style="display:flex;align-items:center;justify-content:center;background:#475569;color:#fff;text-decoration:none;border-radius:8px;padding:12px;font-size:13.5px;font-weight:600;width:100%;box-sizing:border-box;transition:all 0.2s;" onmouseover="this.style.background=\'#334155\'" onmouseout="this.style.background=\'#475569\'">' +
          'Download Risk Summary (CSV)' +
        '</a>';
    }
    modalFileDetailsEl.innerHTML = fileDetailsHtml;
  }

  var modal = document.getElementById('reportModal');
  if (modal) {
    modal.style.display = 'flex';
  }
}

function closeReportModal() {
  document.body.style.overflow = '';
  var modal = document.getElementById('reportModal');
  if (modal) {
    modal.style.display = 'none';
  }
}

function renderRiskScoreTable(requests) {
  var tableBody = document.getElementById('risk-score-table-body');
  if (!tableBody) return;

  var rows = requests.filter(function(record) {
    return String(record.target || '').trim() || String(record.risk_score || '').trim();
  });

  if (!rows.length) {
    tableBody.innerHTML = '<tr><td colspan="7" style="text-align:center;color:#999;padding:28px;">No employee risk scores submitted yet.</td></tr>';
    if (window.dashboardRiskPagination && typeof window.dashboardRiskPagination.update === 'function') {
      window.dashboardRiskPagination.update();
    }
    return;
  }

  var yearColumns = [2024, 2025, 2026, 2027, 2028, 2029];

  tableBody.innerHTML = rows.map(function(record) {
    var company = record.target || record.target_company_code || 'Target Company';
    var recordYear = getRecordYear(record);
    var html = '<tr>' +
      '<td style="padding:12px;">' + escapeHtml(company) + '</td>';
    yearColumns.forEach(function(colYear) {
      if (recordYear === colYear) {
        html += buildRiskScoreCell(record, String(colYear));
      } else {
        html += '<td style="background:#f9f9f9;"></td>';
      }
    });
    html += '</tr>';
    return html;
  }).join('');

  if (window.dashboardRiskPagination && typeof window.dashboardRiskPagination.update === 'function') {
    window.dashboardRiskPagination.update();
  }
}

function showSection(id, navEl) {
  document.querySelectorAll('.section').forEach(function(s) {
    s.classList.remove('active');
  });
  document.querySelectorAll('.entity').forEach(function(e) {
    e.classList.remove('active-entity');
  });
  document.querySelectorAll('.tab-btn').forEach(function(e) {
    e.classList.remove('active-tab');
  });

  var target = document.getElementById('section-' + id);
  if (target) {
    target.style.animation = 'none';
    target.offsetHeight;
    target.style.animation = '';
    target.classList.add('active');
  }

  if (navEl) {
    if (navEl.classList.contains('tab-btn')) {
      navEl.classList.add('active-tab');
    } else {
      navEl.classList.add('active-entity');
    }
  }
}

document.addEventListener("DOMContentLoaded", function() {
  try {
    setupMap();
    loadUserDashboardRiskData();
  } catch (error) {
    console.warn('Dashboard setup failed', error);
    renderRiskScoreTable([]);
  }

  var reportModal = document.getElementById('reportModal');
  if (reportModal) {
    reportModal.addEventListener('click', function(e) {
      if (e.target === this) closeReportModal();
    });
  }

  if (window.initTablePagination) {
    window.dashboardRiskPagination = window.initTablePagination({
      tableBodyId: "risk-score-table-body",
      footerContainerId: "risk-score-pagination-footer",
      itemsPerPage: 10
    });
  }

  var riskSearchInput = document.getElementById('risk-score-search');
  if (riskSearchInput) {
    riskSearchInput.addEventListener('input', function() {
      var term = this.value.trim().toLowerCase();
      var tableBody = document.getElementById('risk-score-table-body');
      if (!tableBody) return;
      var rows = tableBody.querySelectorAll('tr');
      rows.forEach(function(tr) {
        var text = tr.textContent.toLowerCase();
        var match = !term || text.indexOf(term) !== -1;
        tr.classList.toggle('hidden', !match);
      });
      if (window.dashboardRiskPagination) {
        window.dashboardRiskPagination.currentPage = 1;
        window.dashboardRiskPagination.update();
      }
    });
  }
});
