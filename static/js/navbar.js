document.addEventListener('DOMContentLoaded', () => {
  const navbarContainer = document.getElementById('navbar-container');

  if (!navbarContainer || navbarContainer.dataset.loaded === 'true') {
    return;
  }

  navbarContainer.dataset.loaded = 'true';

  const setupNavbar = () => {
      const tokenMeta = navbarContainer.querySelector('#csrf-token-meta');
      if (tokenMeta) {
        window.csrfToken = tokenMeta.dataset.token;
        document.querySelectorAll('input[name="csrf_token"]').forEach(input => {
          input.value = window.csrfToken;
        });
      }

      const navbarEl = navbarContainer.querySelector('.navbar');
      if (navbarEl) {
        if (!sessionStorage.getItem('navbar-animated')) {
          navbarEl.classList.add('animate');
          sessionStorage.setItem('navbar-animated', 'true');
        }
      }

      const path = window.location.pathname.toLowerCase();
      const pageMap = {
        '/request': 'request',
        '/tracking': 'track',
        '/reports': 'reports',
        '/dashboard': 'dashboard',
        '/buy': 'buy',
        '/account': 'account',
        '/credits-history': 'credits',
        '/agreements': 'agreement',
        '/agreement': 'agreement',
        '/proposals': 'proposals',
        '/my-proposal': 'proposals'
      };
      const currentPage = pageMap[path] || (path === '/' ? 'request' : '');

      navbarContainer
        .querySelectorAll('.nav-links a')
        .forEach(link => {
          link.classList.toggle('active', link.dataset.page === currentPage);
        });

      const profileTrigger = navbarContainer.querySelector('#profile-trigger');
      if (profileTrigger) {
        profileTrigger.classList.toggle('active', currentPage === 'account');
      }
      const accountPanel = navbarContainer.querySelector('#account-panel');
      const accountBackdrop = navbarContainer.querySelector('#account-backdrop');
      const accountClose = navbarContainer.querySelector('#account-close');

      const bindProfileEditEvents = () => {
        if (!accountPanel) return;
        const accountLines = accountPanel.querySelectorAll('.account-line');
        accountLines.forEach(line => {
          const button = line.querySelector('button');
          if (!button) return;

          const newButton = button.cloneNode(true);
          button.parentNode.replaceChild(newButton, button);

          newButton.addEventListener('click', () => {
            const btnText = newButton.textContent.trim().toLowerCase();
            let fieldName = '';
            let placeholder = '';
            let inputType = 'text';
            let currentValue = '';

            const spanVal = line.querySelector('span');
            const originalVal = spanVal ? spanVal.textContent.trim() : '';

            if (btnText.includes('name')) {
              fieldName = 'company';
              placeholder = 'Enter Company Name';
              currentValue = originalVal;
            } else if (btnText.includes('email')) {
              fieldName = 'email';
              placeholder = 'Enter New Email';
              inputType = 'email';
              currentValue = originalVal;
            } else if (btnText.includes('password')) {
              fieldName = 'password';
              placeholder = 'Enter New Password';
              inputType = 'password';
              currentValue = '';
            } else if (btnText.includes('mobile')) {
              fieldName = 'phone';
              placeholder = 'Enter Mobile Number';
              currentValue = originalVal;
              if (currentValue.includes('not added')) currentValue = '';
            } else if (btnText.includes('gstin')) {
              fieldName = 'gstin';
              placeholder = 'Enter GSTIN';
              currentValue = originalVal;
              if (currentValue.includes('not added')) currentValue = '';
            } else if (btnText.includes('invoices')) {
              window.location.href = '/buy';
              return;
            }

            if (!fieldName) return;

            const originalHTML = line.innerHTML;
            line.innerHTML = `
              <div class="edit-form-inline" style="display: flex; gap: 8px; width: 100%; align-items: center;">
                <input type="${inputType}" class="edit-input" placeholder="${placeholder}" value="${currentValue}" style="flex: 1; padding: 6px 10px; border: 1.5px solid #0f172a; border-radius: 6px; font-size: 13px; outline: none; font-weight: 500;">
                <button type="button" class="save-edit-btn" style="padding: 6px 12px; background: #dc2626; color: white; border: none; border-radius: 6px; font-size: 12px; font-weight: bold; cursor: pointer; transition: background 0.2s;">Save</button>
                <button type="button" class="cancel-edit-btn" style="padding: 6px 12px; background: #e2e8f0; color: #475569; border: none; border-radius: 6px; font-size: 12px; cursor: pointer;">Cancel</button>
              </div>
            `;

            const input = line.querySelector('.edit-input');
            input.focus();

            line.querySelector('.cancel-edit-btn').addEventListener('click', () => {
              line.innerHTML = originalHTML;
              bindProfileEditEvents();
            });

            line.querySelector('.save-edit-btn').addEventListener('click', async () => {
              const newValue = input.value.trim();
              if ((fieldName === 'company' || fieldName === 'email' || fieldName === 'password') && !newValue) {
                alert(`${placeholder} cannot be empty.`);
                return;
              }

              try {
                const response = await fetch('/update-profile', {
                  method: 'POST',
                  headers: { 
                    'Content-Type': 'application/json',
                    'X-CSRF-Token': window.csrfToken || ""
                  },
                  body: JSON.stringify({ [fieldName]: newValue })
                });

                const result = await response.json();
                if (response.ok && result.ok) {
                  alert(result.message || 'Updated successfully!');
                  sessionStorage.removeItem('navbar-animated');
                  location.reload();
                } else {
                  alert(result.error || 'Failed to update profile.');
                }
              } catch (err) {
                console.error(err);
                alert('Error updating profile.');
              }
            });
          });
        });
      };

      bindProfileEditEvents();

      const setAccountOpen = (isOpen) => {
        if (!profileTrigger || !accountPanel || !accountBackdrop) return;

        profileTrigger.setAttribute('aria-expanded', String(isOpen));
        accountPanel.setAttribute('aria-hidden', String(!isOpen));
        accountPanel.classList.toggle('show', isOpen);
        accountBackdrop.hidden = !isOpen;
        accountBackdrop.classList.toggle('show', isOpen);
      };

      if (profileTrigger) {
        profileTrigger.addEventListener('click', () => {
          const isOpen = profileTrigger.getAttribute('aria-expanded') === 'true';
          setAccountOpen(!isOpen);
        });
      }

      if (accountClose) {
        accountClose.addEventListener('click', () => setAccountOpen(false));
      }

      if (accountBackdrop) {
        accountBackdrop.addEventListener('click', () => setAccountOpen(false));
      }

      document.addEventListener('keydown', event => {
        if (event.key === 'Escape') setAccountOpen(false);
      });
  };

  if (navbarContainer.innerHTML.trim()) {
    // If the navbar is already pre-rendered by Jinja, set up the events immediately
    setupNavbar();
  } else {
    // Otherwise, fetch it asynchronously
    fetch('/navbar.html')
      .then(response => {
        if (!response.ok) {
          throw new Error('Unable to load navbar');
        }
        return response.text();
      })
      .then(html => {
        navbarContainer.innerHTML = html;
        setupNavbar();
      })
      .catch(() => {
        navbarContainer.innerHTML = '';
      });
  }
});
