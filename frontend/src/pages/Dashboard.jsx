import { useState, useEffect } from 'react';
import api from '../api/axios';
import {
    Search,
    Filter,
    ChevronDown,
    Clock,
    AlertCircle,
    CheckCircle2,
    PauseCircle,
    MoreVertical,
    Download
} from 'lucide-react';
import { format } from 'date-fns';

const Dashboard = () => {
    const [tasks, setTasks] = useState([]);
    const [members, setMembers] = useState([]);
    const [loading, setLoading] = useState(true);
    const [filters, setFilters] = useState({
        search: '',
        member: 'All Members',
        status: 'All Statuses'
    });
    const [summary, setSummary] = useState({});
    const [currentUser] = useState(() => JSON.parse(localStorage.getItem('user')));

    useEffect(() => {
        fetchData();
        fetchAllUsers();
        fetchSummary();
    }, [filters]);

    const fetchAllUsers = async () => {
        try {
            const currentUser = JSON.parse(localStorage.getItem('user'));
            // Fetch all users for dropdowns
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
            console.error('Error fetching all users:', error);
        }
    };

    const fetchData = async () => {
        try {
            setLoading(true);
            let params = {};
            if (filters.search) params.search = filters.search;
            if (filters.member !== 'All Members') {
                const member = members.find(m => m.full_name === filters.member);
                if (member) params.assigned_to = member.id;
            }
            if (filters.status !== 'All Statuses') params.status = filters.status;

            const response = await api.get('/tasks/', { params });
            setTasks(response.data.tasks);
        } catch (error) {
            console.error('Error fetching tasks:', error);
        } finally {
            setLoading(false);
        }
    };


    const handleUpdateTask = async (taskId, field, value) => {
        try {
            await api.patch(`/tasks/${taskId}`, { [field]: value });
            // Update local state
            setTasks(prevTasks => prevTasks.map(t => {
                if (t.id === taskId) {
                    let updatedTask = { ...t, [field]: value };

                    if (field === 'assigned_to') {
                        const member = members.find(m => m.id === value);
                        updatedTask = { ...updatedTask, assignee: member };
                    }
                    if (field === 'assigned_by') {
                        const member = members.find(m => m.id === value);
                        updatedTask = { ...updatedTask, assigner: member };
                    }

                    // Update last_updated timestamp on change
                    updatedTask.last_updated = new Date().toISOString();
                    return updatedTask;
                }
                return t;
            }));
            fetchSummary(); // Refresh summary if status changed
        } catch (error) {
            console.error(`Error updating task ${field}:`, error);
        }
    };

    const isEditRestricted = (task) => {
        // Admins and Leadership have full access
        if (currentUser.role === 'admin' || currentUser.role === 'leadership') return false;

        // PMs have full access to PM-created manual tasks
        const isPMCreated = task.assigner?.role === 'project_manager';
        const isBotCreated = task.created_by_bot;

        if (currentUser.role === 'project_manager') {
            return !isPMCreated || isBotCreated;
        }

        // Assignees are restricted to everything except status/comments (enforced by backend)
        return true;
    };

    const fetchSummary = async () => {
        try {
            const response = await api.get('/tasks/summary');
            setSummary(response.data.summary);
        } catch (error) {
            console.error('Error fetching summary:', error);
        }
    };

    const handleExport = async () => {
        try {
            const response = await api.get('/tasks/export', { responseType: 'blob' });
            const url = window.URL.createObjectURL(new Blob([response.data]));
            const link = document.createElement('a');
            link.href = url;
            link.setAttribute('download', 'tasks_export.csv');
            document.body.appendChild(link);
            link.click();
            link.remove();
        } catch (error) {
            console.error('Error exporting tasks:', error);
        }
    };

    const getPriorityBadge = (priority) => {
        const classes = {
            'HIGH': 'badge-high',
            'MEDIUM': 'badge-medium',
            'LOW': 'badge-low'
        };
        const p = priority || 'LOW';
        return <span className={`badge ${classes[p] || 'badge-low'}`}>{p}</span>;
    };

    const getStatusBadge = (status) => {
        const base = "badge ";
        const s = status || '';
        if (s === 'COMPLETED') return <span className={base + "status-completed"}>Completed</span>;
        if (s === 'WIP') return <span className={base + "status-in-progress"}>WIP</span>;
        if (s === 'MOVING_SLOW') return <span className={base + "status-moving-slow"}>Moving Slow</span>;
        if (s === 'OVERDUE') return <span className={base + "status-overdue"}>Overdue</span>;
        if (s === 'PENDING') return <span className={base + "status-pending"}>Pending</span>;
        return <span className={base + "status-assigned"}>{s || '-'}</span>;
    };

    const getHealthBadge = (health) => {
        const base = "badge ";
        const h = health || '';
        if (h === 'ON_TRACK') return <span className={base + "health-on-track"}>On Track</span>;
        if (h === 'AT_RISK') return <span className={base + "health-at-risk"}>At Risk</span>;
        if (h === 'OVERDUE') return <span className={base + "health-overdue"}>Overdue</span>;
        if (h === 'NO_DEADLINE') return <span className={base + "health-no-deadline"}>No Deadline</span>;
        return <span className={base + "status-assigned"}>{h || '-'}</span>;
    };

    return (
        <div className="space-y-6">
            <div className="flex justify-between items-center">
                <h1 className="text-2xl font-bold text-gray-900">Task Dashboard</h1>
                <button
                    onClick={handleExport}
                    className="btn-secondary text-sm"
                >
                    <Download size={16} />
                    Export CSV
                </button>
            </div>

            {/* Summary Stats */}
            <div className="grid grid-cols-2 lg:grid-cols-5 gap-4">
                <div className="bg-white p-4 rounded-xl border border-gray-200 shadow-sm border-t-4 border-t-slate-400">
                    <div className="text-[10px] font-bold text-gray-400 uppercase tracking-wider mb-1">Total Tasks</div>
                    <div className="flex items-center justify-between">
                        <div className="text-2xl font-bold text-gray-900">{summary.Total || 0}</div>
                        <div className="p-1.5 bg-slate-50 text-slate-500 rounded-lg">
                            <MoreVertical size={16} />
                        </div>
                    </div>
                </div>
                <div className="bg-white p-4 rounded-xl border border-gray-200 shadow-sm border-t-4 border-t-[#BF9000]">
                    <div className="text-[10px] font-bold text-[#BF9000] uppercase tracking-wider mb-1">In Progress (WIP)</div>
                    <div className="flex items-center justify-between">
                        <div className="text-2xl font-bold text-gray-900">{summary.WIP || 0}</div>
                        <div className="p-1.5 bg-amber-50 text-[#BF9000] rounded-lg">
                            <Clock size={16} />
                        </div>
                    </div>
                </div>
                <div className="bg-white p-4 rounded-xl border border-gray-200 shadow-sm border-t-4 border-t-[#38761D]">
                    <div className="text-[10px] font-bold text-[#38761D] uppercase tracking-wider mb-1">Completed</div>
                    <div className="flex items-center justify-between">
                        <div className="text-2xl font-bold text-gray-900">{summary.COMPLETED || 0}</div>
                        <div className="p-1.5 bg-emerald-50 text-[#38761D] rounded-lg">
                            <CheckCircle2 size={16} />
                        </div>
                    </div>
                </div>
                <div className="bg-white p-4 rounded-xl border border-gray-200 shadow-sm border-t-4 border-t-[#990000]">
                    <div className="text-[10px] font-bold text-[#990000] uppercase tracking-wider mb-1">Overdue</div>
                    <div className="flex items-center justify-between">
                        <div className="text-2xl font-bold text-gray-900">{summary.OVERDUE || 0}</div>
                        <div className="p-1.5 bg-red-50 text-[#990000] rounded-lg">
                            <AlertCircle size={16} />
                        </div>
                    </div>
                </div>
                <div className="bg-white p-4 rounded-xl border border-gray-200 shadow-sm border-t-4 border-t-gray-400">
                    <div className="text-[10px] font-bold text-gray-500 uppercase tracking-wider mb-1">Pending</div>
                    <div className="flex items-center justify-between">
                        <div className="text-2xl font-bold text-gray-900">{summary.PENDING || 0}</div>
                        <div className="p-1.5 bg-gray-50 text-gray-500 rounded-lg">
                            <PauseCircle size={16} />
                        </div>
                    </div>
                </div>
            </div>

            {/* Filters */}
            <div className="flex flex-col sm:flex-row gap-4 items-center">
                <div className="relative flex-1">
                    <Search className="absolute left-3 top-1/2 -translate-y-1/2 text-gray-400" size={18} />
                    <input
                        type="text"
                        placeholder="Search tasks..."
                        className="input-field pl-10 h-10"
                        value={filters.search}
                        onChange={(e) => setFilters({ ...filters, search: e.target.value })}
                    />
                </div>

                <div className="flex gap-2 w-full sm:w-auto">
                    <select
                        className="input-field h-10 w-full sm:w-48 appearance-none bg-no-repeat bg-[right_0.5rem_center]"
                        style={{ backgroundImage: 'url("data:image/svg+xml,%3Csvg xmlns=\'http://www.w3.org/2000/svg\' fill=\'none\' viewBox=\'0 0 24 24\' stroke=\'currentColor\'%3E%3Cpath stroke-linecap=\'round\' stroke-linejoin=\'round\' stroke-width=\'2\' d=\'M19 9l-7 7-7-7\'/%3E%3C/svg%3E")', backgroundSize: '1rem' }}
                        value={filters.member}
                        onChange={(e) => setFilters({ ...filters, member: e.target.value })}
                    >
                        <option>All Members</option>
                        {members.map(m => (
                            <option key={m.id}>{m.full_name}</option>
                        ))}
                    </select>

                    <select
                        className="input-field h-10 w-full sm:w-48 appearance-none bg-no-repeat bg-[right_0.5rem_center]"
                        style={{ backgroundImage: 'url("data:image/svg+xml,%3Csvg xmlns=\'http://www.w3.org/2000/svg\' fill=\'none\' viewBox=\'0 0 24 24\' stroke=\'currentColor\'%3E%3Cpath stroke-linecap=\'round\' stroke-linejoin=\'round\' stroke-width=\'2\' d=\'M19 9l-7 7-7-7\'/%3E%3C/svg%3E")', backgroundSize: '1rem' }}
                        value={filters.status}
                        onChange={(e) => setFilters({ ...filters, status: e.target.value })}
                    >
                        <option value="All Statuses">All Statuses</option>
                        <option value="WIP">WIP</option>
                        <option value="COMPLETED">Completed</option>
                        <option value="MOVING_SLOW">Moving Slow</option>
                        <option value="OVERDUE">Overdue</option>
                        <option value="PENDING">Pending</option>
                        <option value="BLOCKED">Blocked</option>
                    </select>
                </div>
            </div>

            {/* Task Table */}
            <div className="bg-white rounded-xl border border-gray-200 shadow-sm overflow-hidden">
                <div className="overflow-x-auto">
                    <table className="w-full text-left border-collapse">
                        <thead>
                            <tr className="bg-gray-50 border-b border-gray-200">
                                <th className="px-4 py-4 text-[10px] font-bold text-gray-700 uppercase tracking-wider">Date Assigned</th>
                                <th className="px-4 py-4 text-[10px] font-bold text-gray-700 uppercase tracking-wider">Team</th>
                                <th className="px-4 py-4 text-[10px] font-bold text-gray-700 uppercase tracking-wider">Account Name</th>
                                <th className="px-4 py-4 text-[10px] font-bold text-gray-700 uppercase tracking-wider">Task Type</th>
                                <th className="px-4 py-4 text-[10px] font-bold text-gray-700 uppercase tracking-wider">Task Description</th>
                                <th className="px-4 py-4 text-[10px] font-bold text-gray-700 uppercase tracking-wider">Assigned To</th>
                                <th className="px-4 py-4 text-[10px] font-bold text-gray-700 uppercase tracking-wider">Assigned By</th>
                                <th className="px-4 py-4 text-[10px] font-bold text-gray-700 uppercase tracking-wider">Priority</th>
                                <th className="px-4 py-4 text-[10px] font-bold text-gray-700 uppercase tracking-wider">Deadline</th>
                                <th className="px-4 py-4 text-[10px] font-bold text-gray-700 uppercase tracking-wider">Status</th>
                                <th className="px-4 py-4 text-[10px] font-bold text-gray-700 uppercase tracking-wider">Last Updated</th>
                                <th className="px-4 py-4 text-[10px] font-bold text-gray-700 uppercase tracking-wider">Comments</th>
                                <th className="px-4 py-4 text-[10px] font-bold text-gray-700 uppercase tracking-wider">Task Health</th>
                            </tr>
                        </thead>
                        <tbody className="divide-y divide-gray-200">
                            {loading ? (
                                <tr>
                                    <td colSpan="13" className="px-6 py-10 text-center text-gray-500">
                                        <div className="flex flex-col items-center gap-2">
                                            <div className="w-8 h-8 border-4 border-primary-500 border-t-transparent rounded-full animate-spin"></div>
                                            Loading tasks...
                                        </div>
                                    </td>
                                </tr>
                            ) : tasks.length === 0 ? (
                                <tr>
                                    <td colSpan="13" className="px-6 py-10 text-center text-gray-500">
                                        No tasks found matching your filters.
                                    </td>
                                </tr>
                            ) : (
                                tasks.map((task) => (
                                    <tr key={task.id} className="hover:bg-gray-50 transition-colors group">
                                        <td className="px-4 py-3 text-[11px] text-gray-500 whitespace-nowrap">
                                            {format(new Date(task.date_assigned), 'M-d-yyyy')}
                                        </td>
                                        <td className="px-4 py-3 text-[11px] text-gray-600">
                                            <select
                                                disabled={isEditRestricted(task)}
                                                className={`bg-transparent border-none focus:ring-0 p-0 text-[11px] ${isEditRestricted(task) ? 'opacity-50 cursor-not-allowed' : ''}`}
                                                value={task.team || ''}
                                                onChange={(e) => handleUpdateTask(task.id, 'team', e.target.value)}
                                            >
                                                <option value="">Select Team</option>
                                                <option>Saran</option>
                                                <option>Dina</option>
                                                <option>Akash</option>
                                            </select>
                                        </td>
                                        <td className="px-4 py-3 text-[11px] text-gray-600">
                                            {task.account_name || '-'}
                                        </td>
                                        <td className="px-4 py-3 text-[11px] text-gray-600">
                                            <select
                                                disabled={isEditRestricted(task)}
                                                className={`bg-transparent border-none focus:ring-0 p-0 text-[11px] max-w-[100px] ${isEditRestricted(task) ? 'opacity-50 cursor-not-allowed' : ''}`}
                                                value={task.task_type || ''}
                                                onChange={(e) => handleUpdateTask(task.id, 'task_type', e.target.value)}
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
                                        </td>
                                        <td className="px-4 py-3 max-w-xs">
                                            <div className="text-[11px] font-medium text-gray-900 leading-snug">
                                                {task.task_title}
                                            </div>
                                            {task.description && (
                                                <div className="text-[10px] text-gray-500 leading-tight mt-0.5">
                                                    {task.description}
                                                </div>
                                            )}
                                        </td>
                                        <td className="px-4 py-3 text-[11px] font-semibold text-gray-900">
                                            <select
                                                disabled={isEditRestricted(task)}
                                                className={`bg-transparent border-none focus:ring-0 p-0 text-[11px] font-semibold ${isEditRestricted(task) ? 'opacity-50 cursor-not-allowed' : ''}`}
                                                value={task.assigned_to || ''}
                                                onChange={(e) => handleUpdateTask(task.id, 'assigned_to', e.target.value)}
                                            >
                                                <option value="">Unassigned</option>
                                                {/* Fallback for current assignee if not in members list */}
                                                {task.assigned_to && task.assignee && !members.some(m => m.id === task.assigned_to) && (
                                                    <option value={task.assigned_to}>{task.assignee.full_name}</option>
                                                )}
                                                {members.map(m => (
                                                    <option key={m.id} value={m.id}>{m.full_name}</option>
                                                ))}
                                            </select>
                                        </td>
                                        <td className="px-4 py-3 text-[11px] text-gray-600">
                                            <select
                                                disabled={isEditRestricted(task)}
                                                className={`bg-transparent border-none focus:ring-0 p-0 text-[11px] ${isEditRestricted(task) ? 'opacity-50 cursor-not-allowed' : ''}`}
                                                value={task.assigned_by || ''}
                                                onChange={(e) => handleUpdateTask(task.id, 'assigned_by', e.target.value)}
                                            >
                                                <option value="">System</option>
                                                {/* Fallback for current assigner if not in members list */}
                                                {task.assigned_by && task.assigner && !members.some(m => m.id === task.assigned_by) && (
                                                    <option value={task.assigned_by}>{task.assigner.full_name}</option>
                                                )}
                                                {members.map(m => (
                                                    <option key={m.id} value={m.id}>{m.full_name}</option>
                                                ))}
                                            </select>
                                        </td>
                                        <td className="px-4 py-3 whitespace-nowrap">
                                            <select
                                                disabled={isEditRestricted(task)}
                                                className={`bg-transparent border-none focus:ring-0 p-0 text-[11px] ${isEditRestricted(task) ? 'opacity-50 cursor-not-allowed' : ''}`}
                                                value={task.priority}
                                                onChange={(e) => handleUpdateTask(task.id, 'priority', e.target.value)}
                                            >
                                                <option value="HIGH">High</option>
                                                <option value="MEDIUM">Medium</option>
                                                <option value="LOW">Low</option>
                                            </select>
                                        </td>
                                        <td className="px-4 py-3 text-[11px] text-gray-500 whitespace-nowrap">
                                            {task.deadline ? format(new Date(task.deadline), 'M-d-yyyy') : '-'}
                                        </td>
                                        <td className="px-4 py-3 whitespace-nowrap">
                                            <select
                                                className="bg-transparent border-none focus:ring-0 p-0 text-[11px]"
                                                value={task.status}
                                                onChange={(e) => handleUpdateTask(task.id, 'status', e.target.value)}
                                            >
                                                <option value="WIP">WIP</option>
                                                <option value="COMPLETED">Completed</option>
                                                <option value="MOVING_SLOW">Moving Slow</option>
                                                <option value="OVERDUE">Overdue</option>
                                                <option value="PENDING">Pending</option>
                                                <option value="BLOCKED">Blocked</option>
                                            </select>
                                            <div className="mt-1">
                                                {getStatusBadge(task.status)}
                                            </div>
                                        </td>
                                        <td className="px-4 py-3 text-[11px] text-gray-500 whitespace-nowrap">
                                            {task.last_updated ? format(new Date(task.last_updated), 'M-d-yyyy') : '-'}
                                        </td>
                                        <td className="px-4 py-3 text-[11px] text-gray-600 max-w-xs">
                                            <input
                                                type="text"
                                                className="bg-transparent border-none focus:ring-1 focus:ring-primary-100 p-1 text-[11px] w-full"
                                                value={task.comments || ''}
                                                placeholder="Add comment..."
                                                onBlur={(e) => handleUpdateTask(task.id, 'comments', e.target.value)}
                                                onKeyDown={(e) => {
                                                    if (e.key === 'Enter') {
                                                        handleUpdateTask(task.id, 'comments', e.currentTarget.value);
                                                        e.currentTarget.blur();
                                                    }
                                                }}
                                            />
                                        </td>
                                        <td className="px-4 py-3 text-[11px] text-gray-600 whitespace-nowrap">
                                            <select
                                                disabled={currentUser.role === 'assignee'}
                                                className={`bg-transparent border-none focus:ring-0 p-0 text-[11px] ${currentUser.role === 'assignee' ? 'opacity-50 cursor-not-allowed' : ''}`}
                                                value={task.task_health || ''}
                                                onChange={(e) => handleUpdateTask(task.id, 'task_health', e.target.value)}
                                            >
                                                <option value="ON_TRACK">On Track</option>
                                                <option value="AT_RISK">At Risk</option>
                                                <option value="OVERDUE">Overdue</option>
                                                <option value="NO_DEADLINE">No Deadline</option>
                                            </select>
                                            <div className="mt-1">
                                                {getHealthBadge(task.task_health)}
                                            </div>
                                        </td>
                                    </tr>
                                ))
                            )}
                        </tbody>
                    </table>
                </div>
            </div>
        </div>
    );
};

export default Dashboard;
