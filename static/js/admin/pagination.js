/**
 * Reusable Table Pagination for CRMpro
 * Handles client-side pagination for tables with existing search/filter logic.
 */
class TablePagination {
  constructor(options) {
    this.tableBodyId = options.tableBodyId;
    this.footerContainerId = options.footerContainerId;
    this.rowSelector = options.rowSelector || 'tr';
    this.itemsPerPage = options.itemsPerPage || 10;
    this.currentPage = 1;
    this.visibleRows = [];
    
    this._updating = false;
    this._isInternalChange = false;

    this.init();
  }

  init() {
    const tableBody = document.getElementById(this.tableBodyId);
    if (!tableBody) return;

    this.renderFooter();
    this.update();
    
    // Watch for changes in table body (e.g., from search filters)
    this.observer = new MutationObserver((mutations) => {
      if (this._isInternalChange) return;

      const hasRelevantChange = mutations.some(m => {
        if (m.type === 'childList') return true;
        if (m.type === 'attributes') {
          if (m.attributeName === 'class' || m.attributeName === 'style' || m.attributeName === 'hidden') return true;
        }
        return false;
      });

      if (hasRelevantChange) {
        this.update();
      }
    });
    
    this.observer.observe(tableBody, { 
      attributes: true, 
      childList: true, 
      subtree: true,
      attributeFilter: ['class', 'hidden', 'style']
    });
  }

  update() {
    if (this._updating) return;
    this._updating = true;

    const tableBody = document.getElementById(this.tableBodyId);
    if (!tableBody) {
      this._updating = false;
      return;
    }

    const allPotentialItems = Array.from(tableBody.querySelectorAll(this.rowSelector));
    
    this.visibleRows = allPotentialItems.filter(item => {
      const isSearchHidden = item.classList.contains('hidden') || 
                            (item.style.display === 'none' && !item.classList.contains('pagination-hidden')) || 
                            item.hidden;
      return !isSearchHidden;
    });

    const totalPages = Math.ceil(this.visibleRows.length / this.itemsPerPage) || 1;
    
    if (this.currentPage > totalPages) {
      this.currentPage = totalPages;
    }
    if (this.currentPage < 1) {
      this.currentPage = 1;
    }

    requestAnimationFrame(() => {
      this._isInternalChange = true;
      this.renderPage();
      this.updateFooterUI();
      setTimeout(() => {
        this._isInternalChange = false;
        this._updating = false;
      }, 50);
    });
  }

  renderPage() {
    const startIndex = (this.currentPage - 1) * this.itemsPerPage;
    const endIndex = startIndex + this.itemsPerPage;

    const tableBody = document.getElementById(this.tableBodyId);
    const allRows = Array.from(tableBody.querySelectorAll(this.rowSelector));

    allRows.forEach((row) => {
      const indexInVisible = this.visibleRows.indexOf(row);
      if (indexInVisible !== -1 && indexInVisible >= startIndex && indexInVisible < endIndex) {
        row.classList.remove('pagination-hidden');
      } else {
        row.classList.add('pagination-hidden');
      }
    });
  }

  renderFooter() {
    const container = document.getElementById(this.footerContainerId);
    if (!container) return;

    container.innerHTML = `
      <div class="pagination-controls">
        <div class="pagination-info">
          Showing <span class="range">0-0</span> of <span class="total">0</span> entries
        </div>
        <div class="pagination-buttons">
          <button class="page-btn prev" title="Previous Page">
            <span class="material-symbols-outlined">chevron_left</span>
          </button>
          <div class="page-numbers"></div>
          <button class="page-btn next" title="Next Page">
            <span class="material-symbols-outlined">chevron_right</span>
          </button>
        </div>
      </div>
    `;

    container.querySelector('.prev').onclick = () => {
      if (this.currentPage > 1) {
        this.currentPage--;
        this.update();
      }
    };

    container.querySelector('.next').onclick = () => {
      const totalPages = Math.ceil(this.visibleRows.length / this.itemsPerPage) || 1;
      if (this.currentPage < totalPages) {
        this.currentPage++;
        this.update();
      }
    };
  }

  updateFooterUI() {
    const container = document.getElementById(this.footerContainerId);
    if (!container) return;

    const total = this.visibleRows.length;
    const totalPages = Math.ceil(total / this.itemsPerPage) || 1;
    const start = total === 0 ? 0 : (this.currentPage - 1) * this.itemsPerPage + 1;
    const end = Math.min(this.currentPage * this.itemsPerPage, total);

    container.querySelector('.range').textContent = `${start}-${end}`;
    container.querySelector('.total').textContent = total;

    // Numbers
    const numbersContainer = container.querySelector('.page-numbers');
    numbersContainer.innerHTML = '';

    const pages = this.getVisiblePages(this.currentPage, totalPages);
    pages.forEach(p => {
      if (p === 'ellipsis') {
        const span = document.createElement('span');
        span.className = 'pagination-ellipsis';
        span.textContent = '...';
        numbersContainer.appendChild(span);
      } else {
        const btn = document.createElement('button');
        btn.className = `page-btn num ${p === this.currentPage ? 'active' : ''}`;
        btn.textContent = p;
        btn.onclick = () => {
          this.currentPage = p;
          this.update();
        };
        numbersContainer.appendChild(btn);
      }
    });

    container.querySelector('.prev').disabled = this.currentPage === 1;
    container.querySelector('.next').disabled = this.currentPage === totalPages;
  }

  getVisiblePages(current, total) {
    if (total <= 7) return Array.from({length: total}, (_, i) => i + 1);

    const pages = [1];
    if (current > 3) pages.push('ellipsis');
    
    const start = Math.max(2, current - 1);
    const end = Math.min(total - 1, current + 1);
    
    for (let i = start; i <= end; i++) {
      if (!pages.includes(i)) pages.push(i);
    }

    if (current < total - 2) pages.push('ellipsis');
    if (!pages.includes(total)) pages.push(total);

    return pages;
  }
}

window.initTablePagination = (options) => {
  return new TablePagination(options);
};
