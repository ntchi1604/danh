const csrf = document.querySelector('meta[name="csrf-token"]')?.content || '';
async function api(path, options = {}) {
  const response = await fetch(path, {...options, headers: {'Content-Type':'application/json', 'X-CSRF-Token':csrf, ...options.headers}});
  if (response.status === 401) { location.href='/login'; throw new Error('Phiên đăng nhập hết hạn.'); }
  if (!response.ok) {
    const error = await response.json().catch(() => ({}));
    throw new Error(typeof error.detail === 'string' ? error.detail : 'Dữ liệu chưa hợp lệ. Kiểm tra các trường rồi thử lại.');
  }
  return response.status === 204 ? null : response.json();
}
function toast(message) { const box=document.querySelector('#toast'); box.textContent=message; box.hidden=false; setTimeout(()=>box.hidden=true,5000); }
function payload(form) { return Object.fromEntries(new FormData(form)); }
async function submitForm(form, path, method) {
  const button=form.querySelector('[type=submit]'); button.disabled=true;
  const error=form.querySelector('.form-error'); error.textContent='';
  try { const order=await api(path,{method,body:JSON.stringify(payload(form))}); location.href=`/orders/${order.order_id}`; }
  catch (e) { error.textContent=e.message; button.disabled=false; }
}
const dialog=document.querySelector('#order-dialog');
for (const id of ['new-order','empty-create']) document.getElementById(id)?.addEventListener('click',()=>dialog.showModal());
document.querySelector('#close-dialog')?.addEventListener('click',()=>dialog.close());
document.querySelector('#create-form')?.addEventListener('submit',e=>{e.preventDefault();submitForm(e.currentTarget,'/api/orders','POST');});
document.querySelector('#edit-form')?.addEventListener('submit',e=>{e.preventDefault();submitForm(e.currentTarget,`/api/orders/${e.currentTarget.dataset.orderId}`,'PUT');});
document.querySelector('#preview-priority')?.addEventListener('click',async e=>{
  const form=e.currentTarget.form; if (!form.reportValidity()) return;
  const button=e.currentTarget; button.disabled=true;
  try { const prediction=await api('/api/predict',{method:'POST',body:JSON.stringify({product_description:form.product_description.value})}); const box=document.querySelector('#prediction'); box.textContent=`Gợi ý: ${prediction.priority} · Điểm mô hình ${Math.round(prediction.confidence*100)}% (không phải bảo đảm độ chính xác)`; box.hidden=false; }
  catch(e){toast(e.message);} finally {button.disabled=false;}
});
const deleteDialog = document.querySelector('#delete-dialog');
document.querySelector('#delete-order')?.addEventListener('click', () => {
  deleteDialog.showModal();
  document.querySelector('#cancel-delete').focus();
});
document.querySelector('#cancel-delete')?.addEventListener('click', () => deleteDialog.close());
document.querySelector('#confirm-delete')?.addEventListener('click', async e => {
  const button = e.currentTarget;
  button.disabled = true;
  const error = deleteDialog.querySelector('.form-error');
  error.textContent = '';
  try {
    await api(`/api/orders/${button.dataset.orderId}`, {method: 'DELETE'});
    location.href = '/';
  } catch (e) {
    error.textContent = e.message;
    button.disabled = false;
  }
});
document.querySelector('#logout')?.addEventListener('click',async()=>{try{await api('/logout',{method:'POST'});location.href='/login';}catch(e){toast(e.message);}});
document.querySelector('#retry-email')?.addEventListener('click',async e=>{
  const button=e.currentTarget;button.disabled=true;
  try{await api(`/api/orders/${button.dataset.orderId}/draft`,{method:'POST'});toast('Đã xếp lịch soạn email.');startPolling(button.dataset.orderId,true);}catch(e){toast(e.message);}finally{button.disabled=false;}
});
let polling=false;
async function startPolling(id, waiting=false) {
  if(polling)return;polling=true;
  const message=document.querySelector('#poll-status');
  for(let attempt=0;attempt<30;attempt++){
    message.textContent='Đang theo dõi tiến trình soạn email…';
    await new Promise(resolve=>setTimeout(resolve,2000));
    try{const logs=await api(`/api/orders/${id}/logs`);if(logs.length && !['pending','processing'].includes(logs[0].state)){location.reload();return;}}catch(e){message.textContent=e.message;polling=false;return;}
  }
  message.textContent='Tác vụ đang mất nhiều thời gian. Tải lại trang để kiểm tra; có thể thử lại sau 5 phút nếu bị gián đoạn.';polling=false;
}
if(document.querySelector('.email-log[data-state="pending"],.email-log[data-state="processing"]'))startPolling(document.querySelector('#edit-form').dataset.orderId);
