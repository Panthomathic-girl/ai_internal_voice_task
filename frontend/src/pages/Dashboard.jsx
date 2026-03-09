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

    useEffect(() => {
        fetchData();
        fetchMembers();
        fetchSummary();
    }, [filters]);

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

    const fetchMembers = async () => {
        try {
            const response = await api.get('/users/', { params: { role: 'assignee' } });
            setMembers(response.data.users);
        } catch (error) {
            console.error('Error fetching members:', error);
        }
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
            'High': 'badge-high',
            'Medium': 'badge-medium',
            'Low': 'badge-low'
        };
        return <span className={`badge ${classes[priority] || 'badge-low'}`}>{priority}</span>;
    };

    const getStatusBadge = (status) => {
        const base = "badge ";
        const s = status || '';
        if (s === 'Completed') return <span className={base + "status-completed"}>Completed</span>;
        if (s === 'In Progress' || s === 'WIP') return <span className={base + "status-in-progress"}>WIP</span>;
        if (s === 'Blocked') return <span className={base + "status-blocked"}>Blocked</span>;
        return <span className={base + "status-assigned"}>{s || '-'}</span>;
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
                        <option>All Statuses</option>
                        <option>Assigned</option>
                        <option>In Progress</option>
                        <option>Completed</option>
                        <option>Blocked</option>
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
                                            {format(new Date(task.date_assigned), 'MM-dd-yyyy')}
                                        </td>
                                        <td className="px-4 py-3 text-[11px] text-gray-600">
                                            {task.team || '-'}
                                        </td>
                                        <td className="px-4 py-3 text-[11px] text-gray-600">
                                            {task.account_name || '-'}
                                        </td>
                                        <td className="px-4 py-3 text-[11px] text-gray-600">
                                            {task.task_type || '-'}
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
                                            {task.assignee?.full_name || 'Unassigned'}
                                        </td>
                                        <td className="px-4 py-3 text-[11px] text-gray-600">
                                            {task.assigner?.full_name || 'System'}
                                        </td>
                                        <td className="px-4 py-3 whitespace-nowrap">
                                            {getPriorityBadge(task.priority)}
                                        </td>
                                        <td className="px-4 py-3 text-[11px] text-gray-500 whitespace-nowrap">
                                            {task.deadline ? format(new Date(task.deadline), 'MM-dd-yyyy') : '-'}
                                        </td>
                                        <td className="px-4 py-3 whitespace-nowrap">
                                            {getStatusBadge(task.status)}
                                        </td>
                                        <td className="px-4 py-3 text-[11px] text-gray-500 whitespace-nowrap">
                                            {task.last_updated ? format(new Date(task.last_updated), 'MM-dd-yyyy') : '-'}
                                        </td>
                                        <td className="px-4 py-3 text-[11px] text-gray-600 max-w-xs truncate" title={task.comments}>
                                            {task.comments || '-'}
                                        </td>
                                        <td className="px-4 py-3 text-[11px] text-gray-600">
                                            {task.task_health || '-'}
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
