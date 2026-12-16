const form = document.querySelector('form');

const notice = document.querySelector('[role=status]');
const error = document.querySelector('[role=alert]');
const key = 'orbit.access';


if (form && form.id !== 'calculator') setupAuth();
if (form?.id === 'calculator') setupDashboard();

function setupAuth() {
  const register = form.id === 'register';
  const submit = form.querySelector('button');
  function validate(data) {
    if (!/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(data.email) || !form.elements.email.validity.valid)
      return 'Enter a valid email address.';
    if (register) {
      if (!data.first_name || !data.last_name) return 'Enter your first and last name.';
      if (!/^[a-zA-Z0-9_.-]{3,50}$/.test(data.username))
        return 'Use 3–50 letters, numbers, periods, underscores or hyphens for your username.';
      const p = data.password;
      if (p.length < 8) return 'Use at least 8 characters for your password.';
      if (!/[A-Z]/.test(p) || !/[a-z]/.test(p) || !/[0-9]/.test(p) || !/[!@#$%^&*()_+=\[\]{}|;:,.<>?\-]/.test(p))
        return 'Include uppercase, lowercase, a number and a special character such as !.';
      if (p !== data.confirm_password) return 'Passwords do not match.';
    }
    if (!data.password) return 'Enter your password.';
  }
  
  form.onsubmit = async event => {
    event.preventDefault();
    notice.textContent = '';
    const data = Object.fromEntries(new FormData(form));
    for (const field of ['first_name','last_name','username','email'])
      if (field in data) data[field] = data[field].trim();
    error.textContent = validate(data) || '';
    if (error.textContent) return;
    submit.disabled = true;
    try {
      const response = await fetch('/' + form.id, {
        method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify(data)
      });
      if (response.status === 401) {
        error.textContent = 'Invalid email or password.';
      } else if (!response.ok) {
        const {detail} = await response.json();
        error.textContent = typeof detail === 'string' ? detail : 'Check your details and try again.';
      } else if (register) {
        sessionStorage.removeItem(key);
        form.reset();
        notice.textContent = 'Registration successful. You can now sign in.';
        document.querySelector('footer a').focus();
      } else {
        const {access_token} = await response.json();
        sessionStorage.setItem(key, access_token);
        location.replace("/dashboard");
        form.reset();
      }
    } catch {
      error.textContent = 'Could not connect to your account. Please retry.';
    } finally {
      submit.disabled = false;
    }
  };
}

function setupDashboard() {
  const token = sessionStorage.getItem(key);
  const list = document.querySelector('#history');
  const symbols = {addition: '+', subtraction: '−', multiplication: '×', division: '÷'};
  function signOut() {
    sessionStorage.removeItem(key);
    location.replace('/login');
  }
  if (!token) return signOut();
  document.querySelector('#logout').onclick = signOut;
  async function request(path, options = {}) {
    const response = await fetch(path, {
      ...options,
      headers: {'Content-Type': 'application/json', Authorization: 'Bearer ' + token}
    });
    if (response.status === 401) signOut();
    if (!response.ok) throw new Error('Check the numbers and try again.');
    return response;
  }
  async function refresh() {
    const records = await (await request('/calculations')).json();
    list.replaceChildren();
    for (const record of records) {
      const item = document.createElement('li');
      const expression = document.createElement('span');
      expression.textContent = record.inputs.join(' ' + symbols[record.type] + ' ') + ' = ' + record.result;
      const remove = document.createElement('button');
      remove.textContent = 'Delete';
      remove.onclick = async () => {
        remove.disabled = true;
        try {
          await request('/calculations/' + record.id, {method:'DELETE'});
          await refresh();
        } catch {
          error.textContent = 'Could not update your history. Refresh and try again.';
          remove.disabled = false;
        }
      };
      item.append(expression, remove);
      list.append(item);
    }
    error.textContent = '';
    notice.textContent = 'Login successful. Saved calculations: ' + records.length;
    form.hidden = false;
  }
  form.onsubmit = async event => {
    event.preventDefault();
    const parts = form.elements.inputs.value.split(',').map(value => value.trim());
    const inputs = parts.map(Number);
    if (inputs.length < 2 || parts.includes('') || !inputs.every(Number.isFinite)) {
      error.textContent = 'Enter at least two numbers separated by commas.';
      return;
    }
    const button = form.querySelector('button');
    button.disabled = true;
    try {
      await request('/calculations', {
        method:'POST', body: JSON.stringify({type:form.elements.type.value, inputs})
      });
      await refresh();
    } catch {
      error.textContent = 'Check your inputs and avoid division by zero.';
    } finally {
      button.disabled = false;
    }
  };
  refresh().catch(() => { error.textContent = 'Unable to load your saved calculations.'; });
}
