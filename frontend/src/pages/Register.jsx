import { useState } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import api from '../api/axios';
import { UserPlus, User, Lock, Mail, AlertCircle, CheckCircle } from 'lucide-react';

const Register = () => {
    const [formData, setFormData] = useState({
        full_name: '',
        username: '',
        password: '',
        role: 'assignee',
        team: ''
    });
    const [error, setError] = useState('');
    const [success, setSuccess] = useState(false);
    const [loading, setLoading] = useState(false);
    const navigate = useNavigate();

    const handleSubmit = async (e) => {
        e.preventDefault();
        setError('');
        setLoading(true);

        try {
            await api.post('/auth/register', formData);
            setSuccess(true);
            setTimeout(() => navigate('/login'), 2000);
        } catch (err) {
            setError(err.response?.data?.detail || 'Registration failed.');
        } finally {
            setLoading(false);
        }
    };

    return (
        <div className="min-h-screen flex items-center justify-center bg-gray-50 px-4 py-12 sm:px-6 lg:px-8">
            <div className="max-w-md w-full space-y-8 bg-white p-10 rounded-2xl shadow-xl border border-gray-100">
                <div>
                    <div className="mx-auto h-16 w-16 bg-primary-100 flex items-center justify-center rounded-2xl text-primary-600 mb-6">
                        <UserPlus size={32} />
                    </div>
                    <h2 className="text-center text-3xl font-extrabold text-gray-900 tracking-tight">
                        Join Saran Tracker
                    </h2>
                </div>

                {success ? (
                    <div className="text-center space-y-4">
                        <div className="mx-auto h-12 w-12 bg-emerald-100 flex items-center justify-center rounded-full text-emerald-600">
                            <CheckCircle size={24} />
                        </div>
                        <p className="text-lg font-medium text-gray-900">Registration Successful!</p>
                        <p className="text-sm text-gray-600">Redirecting to login...</p>
                    </div>
                ) : (
                    <form className="space-y-4" onSubmit={handleSubmit}>
                        <div className="relative">
                            <User className="absolute left-3 top-3 text-gray-400" size={20} />
                            <input
                                type="text"
                                required
                                className="input-field pl-11"
                                placeholder="Full Name (e.g. Vikesh)"
                                value={formData.full_name}
                                onChange={(e) => setFormData({ ...formData, full_name: e.target.value })}
                            />
                        </div>
                        <div className="relative">
                            <Mail className="absolute left-3 top-3 text-gray-400" size={20} />
                            <input
                                type="text"
                                required
                                className="input-field pl-11"
                                placeholder="Username"
                                value={formData.username}
                                onChange={(e) => setFormData({ ...formData, username: e.target.value })}
                            />
                        </div>
                        <div className="relative">
                            <Lock className="absolute left-3 top-3 text-gray-400" size={20} />
                            <input
                                type="password"
                                required
                                className="input-field pl-11"
                                placeholder="Password"
                                value={formData.password}
                                onChange={(e) => setFormData({ ...formData, password: e.target.value })}
                            />
                        </div>

                        <div className="grid grid-cols-2 gap-4">
                            <select
                                className="input-field"
                                value={formData.role}
                                onChange={(e) => setFormData({ ...formData, role: e.target.value })}
                            >
                                <option value="assignee">Assignee</option>
                                <option value="leadership">Leadership</option>
                                <option value="admin">Admin</option>
                            </select>
                            <input
                                type="text"
                                className="input-field"
                                placeholder="Team (e.g. Dina)"
                                value={formData.team}
                                onChange={(e) => setFormData({ ...formData, team: e.target.value })}
                            />
                        </div>

                        {error && (
                            <div className="flex items-center gap-2 p-3 text-sm text-red-600 bg-red-50 rounded-lg border border-red-100">
                                <AlertCircle size={18} />
                                {error}
                            </div>
                        )}

                        <button
                            type="submit"
                            disabled={loading}
                            className="w-full btn-primary justify-center h-12 shadow-lg shadow-primary-200"
                        >
                            {loading ? 'Processing...' : 'Register'}
                        </button>
                    </form>
                )}

                <div className="text-center">
                    <p className="text-sm text-gray-600">
                        Already have an account?{' '}
                        <Link to="/login" className="font-semibold text-primary-600 hover:text-primary-500">
                            Sign in
                        </Link>
                    </p>
                </div>
            </div>
        </div>
    );
};

export default Register;
