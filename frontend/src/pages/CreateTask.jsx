import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import api from '../api/axios';
import { PlusCircle, Calendar, Tag, User, Briefcase, Flag, AlertCircle, CheckCircle } from 'lucide-react';

const CreateTask = () => {
    const [formData, setFormData] = useState({
        task_title: '',
        description: '',
        assigned_to: '',
        team: '',
        account_name: '',
        task_type: 'Proposal',
        priority: 'MEDIUM',
        deadline: '',
        status: 'WIP',
        task_health: 'ON_TRACK',
        comments: '',
    });
    const [members, setMembers] = useState([]);
    const [error, setError] = useState('');
    const [success, setSuccess] = useState(false);
    const [loading, setLoading] = useState(false);
    const navigate = useNavigate();

    useEffect(() => {
        fetchMembers();
    }, []);

    const fetchMembers = async () => {
        try {
            const currentUser = JSON.parse(localStorage.getItem('user'));
            const response = await api.get('/users/', { params: { page_size: 100 } });
            let allUsers = response.data.users;

            // Filter users based on admin team, Saran is visible to everyone
            if (currentUser && currentUser.role !== 'admin' && currentUser.team !== 'cross-team') {
                allUsers = allUsers.filter(u =>
                    u.team === currentUser.team ||
                    u.team === 'cross-team' ||
                    u.full_name === 'Saran'
                );
            }
            setMembers(allUsers);
        } catch (error) {
            console.error('Error fetching members:', error);
        }
    };

    const handleSubmit = async (e) => {
        e.preventDefault();
        setError('');
        setLoading(true);

        try {
            const payload = { ...formData };
            if (!payload.assigned_to) delete payload.assigned_to;
            if (!payload.deadline) delete payload.deadline;

            await api.post('/tasks/', payload);
            setSuccess(true);
            setTimeout(() => navigate('/'), 1500);
        } catch (err) {
            setError(err.response?.data?.detail || 'Failed to create task.');
        } finally {
            setLoading(false);
        }
    };

    return (
        <div className="max-w-2xl mx-auto py-8 px-4">
            <div className="bg-white rounded-2xl shadow-xl border border-gray-100 overflow-hidden">
                <div className="bg-primary-600 px-8 py-6">
                    <h2 className="text-2xl font-bold text-white flex items-center gap-3">
                        <PlusCircle size={28} />
                        Create New Task
                    </h2>
                    <p className="text-primary-100 mt-1">Manual task assignment for the team.</p>
                </div>

                <form className="p-8 space-y-6" onSubmit={handleSubmit}>
                    <div className="space-y-4">
                        <div>
                            <label className="block text-sm font-semibold text-gray-700 mb-1">Task Title <span className="text-red-500">*</span></label>
                            <input
                                type="text"
                                required
                                className="input-field"
                                placeholder="e.g. Prepare Synnect proposal"
                                value={formData.task_title}
                                onChange={(e) => setFormData({ ...formData, task_title: e.target.value })}
                            />
                        </div>

                        <div>
                            <label className="block text-sm font-semibold text-gray-700 mb-1">Description</label>
                            <textarea
                                className="input-field min-h-[100px]"
                                placeholder="Add detailed task instructions..."
                                value={formData.description}
                                onChange={(e) => setFormData({ ...formData, description: e.target.value })}
                            />
                        </div>

                        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                            <div>
                                <label className="block text-sm font-semibold text-gray-700 mb-1 flex items-center gap-2">
                                    <User size={16} /> Assigned To
                                </label>
                                <select
                                    className="input-field"
                                    value={formData.assigned_to}
                                    onChange={(e) => setFormData({ ...formData, assigned_to: e.target.value })}
                                >
                                    <option value="">Select a member</option>
                                    {members.map(m => (
                                        <option key={m.id} value={m.id}>{m.full_name}</option>
                                    ))}
                                </select>
                            </div>

                            <div>
                                <label className="block text-sm font-semibold text-gray-700 mb-1 flex items-center gap-2">
                                    <Calendar size={16} /> Deadline
                                </label>
                                <input
                                    type="date"
                                    className="input-field"
                                    value={formData.deadline}
                                    onChange={(e) => setFormData({ ...formData, deadline: e.target.value })}
                                />
                            </div>
                        </div>

                        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                            <div>
                                <label className="block text-sm font-semibold text-gray-700 mb-1 flex items-center gap-2">
                                    <Briefcase size={16} /> Project / Account
                                </label>
                                <input
                                    type="text"
                                    className="input-field"
                                    placeholder="e.g. Synnect"
                                    value={formData.account_name}
                                    onChange={(e) => setFormData({ ...formData, account_name: e.target.value })}
                                />
                            </div>

                            <div>
                                <label className="block text-sm font-semibold text-gray-700 mb-1 flex items-center gap-2">
                                    <Tag size={16} /> Task Type
                                </label>
                                <select
                                    className="input-field"
                                    value={formData.task_type}
                                    onChange={(e) => setFormData({ ...formData, task_type: e.target.value })}
                                >
                                    <option>Pre-sales Call/Meeting</option>
                                    <option>RFP</option>
                                    <option>Proposal</option>
                                    <option>Delivery</option>
                                    <option>Escalation</option>
                                    <option>Email Reply</option>
                                    <option>Profile Sourcing</option>
                                    <option>Resource Allocation</option>
                                    <option>Sign off</option>
                                    <option>Contracts</option>
                                    <option>Payment follow up</option>
                                    <option>Kick off Meeting</option>
                                    <option>Client Meeting setup/Invite</option>
                                    <option>Follow up</option>
                                    <option>Project Status</option>
                                    <option>Approach/Plan</option>
                                    <option>Prototype</option>
                                </select>
                            </div>
                        </div>

                        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                            <div>
                                <label className="block text-sm font-semibold text-gray-700 mb-1 flex items-center gap-2">
                                    <Tag size={16} /> Team
                                </label>
                                <select
                                    className="input-field"
                                    value={formData.team}
                                    onChange={(e) => setFormData({ ...formData, team: e.target.value })}
                                >
                                    <option value="">Select Team</option>
                                    <option>Saran</option>
                                    <option>Dina</option>
                                    <option>Akash</option>
                                </select>
                            </div>

                            <div>
                                <label className="block text-sm font-semibold text-gray-700 mb-1 flex items-center gap-2">
                                    <Tag size={16} /> Status
                                </label>
                                <select
                                    className="input-field"
                                    value={formData.status}
                                    onChange={(e) => setFormData({ ...formData, status: e.target.value })}
                                >
                                    <option value="WIP">WIP</option>
                                    <option value="COMPLETED">Completed</option>
                                    <option value="MOVING_SLOW">Moving Slow</option>
                                    <option value="OVERDUE">Overdue</option>
                                    <option value="PENDING">Pending</option>
                                    <option value="BLOCKED">Blocked</option>
                                </select>
                            </div>
                        </div>

                        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                            <div>
                                <label className="block text-sm font-semibold text-gray-700 mb-1 flex items-center gap-2">
                                    <AlertCircle size={16} /> Task Health
                                </label>
                                <select
                                    className="input-field"
                                    value={formData.task_health}
                                    onChange={(e) => setFormData({ ...formData, task_health: e.target.value })}
                                >
                                    <option value="ON_TRACK">On Track</option>
                                    <option value="AT_RISK">At Risk</option>
                                    <option value="OVERDUE">Overdue</option>
                                    <option value="NO_DEADLINE">No Deadline</option>
                                </select>
                            </div>

                            <div>
                                <label className="block text-sm font-semibold text-gray-700 mb-1 flex items-center gap-2">
                                    <Flag size={16} /> Priority
                                </label>
                                <div className="flex gap-4">
                                    {['HIGH', 'MEDIUM', 'LOW'].map((p) => (
                                        <label key={p} className="flex items-center gap-2 cursor-pointer group">
                                            <input
                                                type="radio"
                                                name="priority"
                                                className="w-4 h-4 text-primary-600 border-gray-300 focus:ring-primary-500"
                                                checked={formData.priority === p}
                                                onChange={() => setFormData({ ...formData, priority: p })}
                                            />
                                            <span className={`text-sm ${formData.priority === p ? 'text-primary-600 font-bold' : 'text-gray-600'}`}>{p}</span>
                                        </label>
                                    ))}
                                </div>
                            </div>
                        </div>

                        <div>
                            <label className="block text-sm font-semibold text-gray-700 mb-1">Comments</label>
                            <textarea
                                className="input-field min-h-[80px]"
                                placeholder="Add comments or status updates..."
                                value={formData.comments}
                                onChange={(e) => setFormData({ ...formData, comments: e.target.value })}
                            />
                        </div>
                    </div>

                    {error && (
                        <div className="flex items-center gap-2 p-3 text-sm text-red-600 bg-red-50 rounded-lg border border-red-100">
                            <AlertCircle size={18} />
                            {error}
                        </div>
                    )}

                    {success && (
                        <div className="flex items-center gap-2 p-3 text-sm text-emerald-600 bg-emerald-50 rounded-lg border border-emerald-100">
                            <CheckCircle size={18} />
                            Task created successfully! Redirecting...
                        </div>
                    )}

                    <div className="flex gap-4 pt-4">
                        <button
                            type="button"
                            onClick={() => navigate('/')}
                            className="flex-1 btn-secondary justify-center h-12"
                        >
                            Cancel
                        </button>
                        <button
                            type="submit"
                            disabled={loading}
                            className="flex-1 btn-primary justify-center h-12 shadow-lg shadow-primary-200"
                        >
                            {loading ? 'Creating...' : 'Create Task'}
                        </button>
                    </div>
                </form>
            </div>
        </div>
    );
};

export default CreateTask;
