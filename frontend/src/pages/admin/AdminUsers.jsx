import { useEffect, useState, useRef } from 'react';
import { Link } from 'react-router-dom';
import { useAuth } from '../../hooks/useAuth';
import { ArrowLeft, LogOut, Trash2, Upload, AlertCircle, CheckCircle, Save, Key } from 'lucide-react';

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000';

const AdminUsers = () => {
  const { user, logout } = useAuth();
  const [users, setUsers] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [uploadSuccess, setUploadSuccess] = useState('');
  const [actionLoadingId, setActionLoadingId] = useState('');
  const fileInputRef = useRef(null);

  // Password Change State
  const [deleteModalOpen, setDeleteModalOpen] = useState(false);
  const [deleteTargetUser, setDeleteTargetUser] = useState(null);
  const [passwordModalOpen, setPasswordModalOpen] = useState(false);
  const [passwordTargetUser, setPasswordTargetUser] = useState(null);
  const [newPassword, setNewPassword] = useState('');
  const [passwordLoading, setPasswordLoading] = useState(false);

  // CSV Review State
  const [csvData, setCsvData] = useState([]);
  const [isReviewing, setIsReviewing] = useState(false);
  const [csvLoading, setCsvLoading] = useState(false);

  const fetchUsers = async () => {
    setLoading(true);
    setError('');

    try {
      const response = await fetch(`${API_BASE_URL}/admin/users`, {
        headers: { Authorization: `Bearer ${localStorage.getItem('token')}` },
      });

      if (!response.ok) {
        const payload = await response.json().catch(() => ({}));
        throw new Error(payload.detail || 'Failed to load users');
      }

      setUsers(await response.json());
    } catch (err) {
      setError(err.message || 'Failed to load users');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchUsers();
  }, []);

  const runAction = async (url, options = {}) => {
    const response = await fetch(url, {
      ...options,
      headers: {
        Authorization: `Bearer ${localStorage.getItem('token')}`,
        ...(options.headers || {}),
      },
    });

    if (!response.ok) {
      const payload = await response.json().catch(() => ({}));
      throw new Error(payload.detail || 'Action failed');
    }
    return response.json().catch(() => ({}));
  };

  const handleToggleStatus = async (targetUser) => {
    setActionLoadingId(targetUser._id);
    setError('');
    try {
      await runAction(
        `${API_BASE_URL}/admin/users/${targetUser._id}/status?is_active=${targetUser.is_active ? 'false' : 'true'}`,
        { method: 'PATCH' }
      );
      await fetchUsers();
    } catch (err) {
      setError(err.message || 'Failed to update user status');
    } finally {
      setActionLoadingId('');
    }
  };

  const validateCsvData = async (rows) => {
    const emails = rows.map(r => r.email).filter(e => e && e.includes('@'));
    let existingEmails = [];
    
    if (emails.length > 0) {
      try {
        const resp = await fetch(`${API_BASE_URL}/admin/users/bulk-validate`, {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
            Authorization: `Bearer ${localStorage.getItem('token')}`
          },
          body: JSON.stringify({ emails })
        });
        if (resp.ok) {
          const data = await resp.json();
          existingEmails = data.existing_emails || [];
        }
      } catch (err) {
        console.error('Bulk validate failed', err);
      }
    }

    return rows.map((row) => {
      const issues = [];
      if (!row.name || !row.name.trim()) issues.push('Missing name');
      if (!row.email || !row.email.includes('@')) issues.push('Invalid email');
      else if (existingEmails.includes(row.email.trim())) issues.push('Email already taken');
      
      if (!row.password || String(row.password).length < 6) issues.push('Password too short');
      
      const roleStr = row.role?.toLowerCase()?.trim() || '';
      if (!['student', 'teacher', 'admin'].includes(roleStr)) issues.push('Invalid role');
      
      return { ...row, issues };
    });
  };

  const handleFileUpload = async (e) => {
    const file = e.target.files[0];
    if (!file) return;

    setError('');
    setUploadSuccess('');
    setCsvLoading(true);

    try {
      const text = await file.text();
      const lines = text.split(/\r?\n/).map(l => l.trim()).filter(l => l.length > 0);
      
      if (lines.length < 2) {
        throw new Error('CSV is empty or missing data.');
      }

      const headers = lines[0].toLowerCase().split(',').map(h => h.trim());
      const nameIdx = headers.indexOf('name');
      const emailIdx = headers.indexOf('email');
      const passIdx = headers.indexOf('password');
      const roleIdx = headers.indexOf('role');

      if (nameIdx === -1 || emailIdx === -1 || passIdx === -1 || roleIdx === -1) {
         throw new Error('CSV needs name, email, password, and role headers.');
      }

      const parsedRows = [];
      for (let i = 1; i < lines.length; i++) {
        const rowData = lines[i].split(',').map(cell => cell?.trim() || '');
        parsedRows.push({
          id: Math.random().toString(36).substring(2, 9),
          name: rowData[nameIdx] || '',
          email: rowData[emailIdx] || '',
          password: rowData[passIdx] || '',
          role: rowData[roleIdx] || ''
        });
      }

      const validatedRows = await validateCsvData(parsedRows);
      setCsvData(validatedRows);
      setIsReviewing(true);
    } catch (err) {
      setError(err.message);
    } finally {
      setCsvLoading(false);
      if (fileInputRef.current) {
        fileInputRef.current.value = '';
      }
    }
  };

  const handleCsvChange = (id, field, value) => {
    setCsvData(prev => prev.map(row => row.id === id ? { ...row, [field]: value } : row));
  };

  const handleRevalidate = async () => {
    setCsvLoading(true);
    const validatedRows = await validateCsvData(csvData);
    setCsvData(validatedRows);
    setCsvLoading(false);
  };

  const handleSubmitCsv = async () => {
    if (csvData.some(r => r.issues.length > 0)) {
      setError('Please fix all row errors before submitting.');
      return;
    }
    
    setCsvLoading(true);
    setError('');

    try {
      const headers = ['name', 'email', 'password', 'role'];
      const csvLines = [headers.join(',')];
      
      for(const row of csvData) {
         csvLines.push([row.name, row.email, row.password, row.role].join(','));
      }
      
      const blob = new Blob([csvLines.join('\n')], { type: 'text/csv' });
      const formData = new FormData();
      formData.append('file', blob, 'upload.csv');

      const response = await fetch(`${API_BASE_URL}/admin/users/bulk-upload`, {
        method: 'POST',
        headers: { Authorization: `Bearer ${localStorage.getItem('token')}` },
        body: formData,
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.detail || 'Upload failed');
      }

      setUploadSuccess(data.message || 'Successfully imported users');
      setIsReviewing(false);
      setCsvData([]);
      fetchUsers();
    } catch (err) {
      setError(err.message);
    } finally {
      setCsvLoading(false);
    }
  };

  const handleCsvDeleteRow = (id) => {
     setCsvData(prev => prev.filter(r => r.id !== id));
  };

  const downloadTemplate = () => {
    const csvContent = "name,email,password,role\nstudent one,student1@gmail.com,pass123,student";
    const blob = new Blob([csvContent], { type: 'text/csv' });
    const url = window.URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = 'user_import_template.csv';
    document.body.appendChild(a);
    a.click();
    window.URL.revokeObjectURL(url);
    document.body.removeChild(a);
  };

  const handleDeleteClick = (user) => {
    setDeleteTargetUser(user);
    setDeleteModalOpen(true);
  };

  const confirmDelete = async () => {
    if (!deleteTargetUser) return;
    setActionLoadingId(deleteTargetUser._id);
    setError('');
    try {
      await runAction(`${API_BASE_URL}/admin/users/${deleteTargetUser._id}`, { method: 'DELETE' });
      await fetchUsers();
      setDeleteModalOpen(false);
      setDeleteTargetUser(null);
    } catch (err) {
      setError(err.message);
    } finally {
      setActionLoadingId('');
    }
  };

  const handleOpenPasswordModal = (targetUser) => {
    setPasswordTargetUser(targetUser);
    setNewPassword('');
    setPasswordModalOpen(true);
  };

  const submitPasswordChange = async () => {
    if (newPassword.length < 6) {
      setError('Password must be at least 6 characters.');
      return;
    }
    setPasswordLoading(true);
    setError('');
    
    try {
      const resp = await fetch(`${API_BASE_URL}/admin/users/${passwordTargetUser._id}/password`, {
        method: 'PATCH',
        headers: {
          'Content-Type': 'application/json',
          Authorization: `Bearer ${localStorage.getItem('token')}`
        },
        body: JSON.stringify({ new_password: newPassword })
      });
      
      const data = await resp.json();
      if (!resp.ok) throw new Error(data.detail || 'Password update failed');
      
      setUploadSuccess(`Password successfully updated for ${passwordTargetUser.name}.`);
      setPasswordModalOpen(false);
      setPasswordTargetUser(null);
      setNewPassword('');
    } catch (err) {
      setError(err.message);
    } finally {
      setPasswordLoading(false);
    }
  };
  
  const hasErrors = csvData.some(r => r.issues.length > 0);

  return (
    <div className="page-shell">
      <header className="page-header">
        <div className="page-header__inner sm:px-6 lg:px-8 flex justify-between items-center">
          <div>
            <Link to="/admin" className="inline-flex items-center gap-2 text-gray-600 hover:text-gray-900 mb-2">
              <ArrowLeft className="w-4 h-4" /> Back to Dashboard
            </Link>
            <h1 className="text-2xl font-bold text-gray-900">User Management</h1>
          </div>
        </div>
      </header>

      <main className="page-main sm:px-6 lg:px-8">
        {error && <div className="mb-4 p-3 bg-red-50 border border-red-200 text-red-700">{error}</div>}
        {uploadSuccess && <div className="mb-4 p-3 bg-green-50 border border-green-200 text-green-700">{uploadSuccess}</div>}

        {isReviewing ? (
          <div className="card mb-8">
            <div className="flex justify-between items-center mb-4">
              <h2 className="text-xl font-bold">Review Users</h2>
              <div className="flex gap-2">
                <button onClick={() => { setIsReviewing(false); setCsvData([]); }} className="btn-secondary">Cancel</button>
                <button onClick={handleRevalidate} className="btn-secondary text-indigo-700">Re-Validate</button>
                <button onClick={handleSubmitCsv} disabled={hasErrors || csvLoading} className="btn-primary flex items-center gap-2">
                  <Save className="w-4 h-4" /> Submit
                </button>
              </div>
            </div>
            
            {hasErrors && (
              <div className="mb-4 p-3 bg-yellow-50 text-yellow-800 rounded border border-yellow-200 flex items-center gap-2">
                <AlertCircle className="w-5 h-5" /> <span>Fix marked rows before submitting. Click Re-Validate after fixes.</span>
              </div>
            )}

            <table className="w-full text-sm mt-4 border-t">
              <thead className="bg-gray-50 border-b">
                <tr>
                  <th className="p-3 text-left">Err</th>
                  <th className="p-3 text-left">Name</th>
                  <th className="p-3 text-left">Email</th>
                  <th className="p-3 text-left">Password</th>
                  <th className="p-3 text-left">Role</th>
                  <th className="p-3 text-left">Act</th>
                </tr>
              </thead>
              <tbody>
                {csvData.map((row) => (
                  <tr key={row.id} className={row.issues.length > 0 ? 'bg-red-50' : ''}>
                    <td className="p-3">
                      {row.issues.length > 0 ? (
                        <div className="flex flex-col gap-1">
                          <AlertCircle className="w-5 h-5 text-red-600" title={row.issues.join(', ')} />
                          <span className="text-xs text-red-600 font-medium">{row.issues.join(', ')}</span>
                        </div>
                      ) : (
                        <CheckCircle className="w-5 h-5 text-green-500" />
                      )}
                    </td>
                    <td className="p-3"><input className="w-full p-1 border" value={row.name} onChange={e => handleCsvChange(row.id, 'name', e.target.value)} /></td>
                    <td className="p-3"><input className="w-full p-1 border" value={row.email} onChange={e => handleCsvChange(row.id, 'email', e.target.value)} /></td>
                    <td className="p-3"><input className="w-full p-1 border" value={row.password} onChange={e => handleCsvChange(row.id, 'password', e.target.value)} /></td>
                    <td className="p-3"><input className="w-full p-1 border" value={row.role} onChange={e => handleCsvChange(row.id, 'role', e.target.value)} /></td>
                    <td className="p-3">
                       <button onClick={() => handleCsvDeleteRow(row.id)}><Trash2 className="w-4 h-4 text-red-500"/></button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <div className="space-y-6">
            <div className="bg-white rounded-xl shadow-md p-6 border border-gray-100">
              <div className="flex justify-between items-center mb-4 border-b pb-2">
                <h2 className="text-xl font-bold">Bulk CSV Upload</h2>
                <button
                  type="button"
                  onClick={downloadTemplate}
                  className="text-sm font-medium text-indigo-600 hover:text-indigo-800 flex items-center gap-1 bg-indigo-50 px-3 py-1 rounded-md"
                >
                  📄 Download Template
                </button>
              </div>
              <div className="border-2 border-dashed border-indigo-200 bg-indigo-50 rounded-lg p-6 text-center hover:bg-indigo-100 transition-colors">
                <input type="file" accept=".csv" onChange={handleFileUpload} className="hidden" id="file-upload" />
                <label htmlFor="file-upload" className="cursor-pointer block">
                  <span className="block text-indigo-700 font-bold mb-1">Click to browse CSV files</span>
                  <span className="block text-xs text-indigo-500 mb-2">Format: name, email, password, role</span>
                  <span className="inline-block px-2 py-1 bg-yellow-100 text-yellow-800 text-xs rounded-full font-medium">Valid roles: student, teacher, admin</span>
                </label>
              </div>
            </div>

            <div className="bg-white rounded-xl shadow-md p-6 border border-gray-100">
               <h2 className="text-xl font-bold mb-4">Users ({users.length})</h2>
             <table className="w-full">
              <thead><tr className="border-b"><th className="text-left py-3">Name</th><th className="text-left py-3">Email</th><th className="text-left py-3">Role</th><th className="text-left py-3">Actions</th></tr></thead>
              <tbody>
                 {users.map(u => (
                   <tr key={u._id} className="border-b">
                     <td className="py-3">{u.name}</td>
                     <td className="py-3">{u.email}</td>
                     <td className="py-3">{u.role}</td>
                     <td className="py-3 flex items-center gap-3">
                       <button onClick={() => handleOpenPasswordModal(u)} title="Change Password" aria-label="Change Password">
                         <Key className="w-4 h-4 text-blue-600 hover:text-blue-800" />
                       </button>
                      <button onClick={() => handleDeleteClick(u)} title="Delete User">
                         <Trash2 className="w-4 h-4 text-red-500 hover:text-red-700" />
                       </button>
                     </td>
                   </tr>
                 ))}
              </tbody>
             </table>
          </div>
          </div>
        )}
      </main>

      {/* Delete Confirmation Modal */}
      {deleteModalOpen && deleteTargetUser && (
        <div className="fixed inset-0 z-[60] flex items-center justify-center bg-black/50 p-4">
          <div className="bg-white rounded-xl shadow-2xl p-6 w-full max-w-sm animate-fade-in overflow-hidden">
            <h2 className="text-xl font-bold mb-2">Delete User</h2>
            <p className="text-gray-600 mb-6">
              Are you sure you want to permanently delete <strong className="text-gray-900">{deleteTargetUser.name}</strong>?
              This action cannot be undone.
            </p>
            <div className="flex gap-4">
              <button 
                onClick={() => setDeleteModalOpen(false)} 
                className="flex-1 py-2 font-bold text-gray-600 bg-gray-100 hover:bg-gray-200 rounded-lg transition-colors"
                disabled={actionLoadingId !== ''}
              >
                Cancel
              </button>
              <button 
                onClick={confirmDelete}
                className="flex-1 py-2 font-bold text-white bg-red-600 hover:bg-red-700 rounded-lg transition-colors flex items-center justify-center"
                disabled={actionLoadingId !== ''}
              >
                {actionLoadingId === deleteTargetUser._id ? (
                    <>
                      <div className="w-4 h-4 mr-2 border-2 border-white border-t-transparent rounded-full animate-spin"></div>
                      Deleting...
                    </>
                ) : 'Delete'}
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Password Reset Modal */}
      {passwordModalOpen && passwordTargetUser && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4">
          <div className="bg-white rounded-xl shadow-2xl p-6 w-full max-w-md animate-fade-in shadow-xl overflow-hidden">
            <h2 className="text-xl font-bold mb-2">Change Password</h2>
            <p className="text-sm text-gray-600 mb-6">Enter a new secure password for <strong className="text-gray-900">{passwordTargetUser.email}</strong></p>
            
            <div className="mb-6">
              <label className="block text-sm font-semibold text-gray-700 mb-1">New Password (Min 6 chars)</label>
              <input
                type="text"
                autoFocus
                value={newPassword}
                onChange={(e) => setNewPassword(e.target.value)}
                className="input-field w-full"
                placeholder="e.g. j0hn!s3cur3"
              />
            </div>
            
            <div className="flex justify-end gap-3 pt-2">
              <button onClick={() => setPasswordModalOpen(false)} className="px-4 py-2 border border-gray-300 rounded font-medium text-gray-700 hover:bg-gray-50 transition-colors">
                Cancel
              </button>
              <button 
                onClick={submitPasswordChange} 
                disabled={passwordLoading || newPassword.length < 6}
                className="px-5 py-2 bg-blue-600 text-white rounded font-medium disabled:opacity-50 hover:bg-blue-700 transition-colors"
               >
                {passwordLoading ? 'Saving...' : 'Update Password'}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
export default AdminUsers;