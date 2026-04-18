import { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import { ArrowLeft, BrainCircuit, Clock, AlertTriangle } from 'lucide-react';
import NotificationBell from '../../components/NotificationBell';
import {
  Chart as ChartJS,
  CategoryScale,
  LinearScale,
  BarElement,
  PointElement,
  LineElement,
  Title,
  Tooltip,
  Legend,
} from 'chart.js';
import { Bar, Line } from 'react-chartjs-2';

ChartJS.register(
  CategoryScale,
  LinearScale,
  BarElement,
  PointElement,
  LineElement,
  Title,
  Tooltip,
  Legend
);

const AdminAnalytics = () => {
  const [data, setData] = useState({ performance_analytics: [], dispute_analytics: [] });
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const fetchAnalytics = async () => {
      try {
        const response = await fetch(
          `${import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000'}/admin/analytics`,
          {
            headers: {
              Authorization: `Bearer ${localStorage.getItem('token')}`,
            },
          }
        );
        const result = await response.json();
        setData(result);
      } catch (error) {
        console.error('Failed to fetch analytics:', error);
      } finally {
        setLoading(false);
      }
    };

    fetchAnalytics();
  }, []);

  const validPerformance = data.performance_analytics?.filter(q => q.total_completed > 0) || [];

  const scoreData = {
    labels: validPerformance.map(q => q.title),
    datasets: [
      {
        label: 'Average Score %',
        data: validPerformance.map(q => q.avg_score_percentage),
        backgroundColor: 'rgba(59, 130, 246, 0.8)',
        borderColor: 'rgb(37, 99, 235)',
        borderWidth: 1,
        borderRadius: 4,
        maxBarThickness: 80,
        minBarLength: 10,
      }
    ]
  };

  const timeData = {
    labels: validPerformance.map(q => q.title),
    datasets: [
      {
        label: 'Average Time (Seconds)',
        data: validPerformance.map(q => Math.round(q.avg_time_taken || 0)),
        backgroundColor: 'rgba(16, 185, 129, 0.8)',
        borderColor: 'rgb(5, 150, 105)',
        borderWidth: 1,
        borderRadius: 4,
        maxBarThickness: 80,
        minBarLength: 10,
      }
    ]
  };

  const validDisputes = data.dispute_analytics?.filter(q => q.title !== 'Unknown Quiz') || [];

  const disputeData = {
    labels: validDisputes.map(q => q.title),
    datasets: [
      {
        label: 'Pending Disputes',
        data: validDisputes.map(q => q.pending_disputes),
        backgroundColor: 'rgba(234, 179, 8, 0.8)',
        borderColor: 'rgb(202, 138, 4)',
        borderWidth: 1,
        borderRadius: 4,
        maxBarThickness: 80,
      },
      {
        label: 'Resolved Disputes',
        data: validDisputes.map(q => q.resolved_disputes),
        backgroundColor: 'rgba(34, 197, 94, 0.8)',
        borderColor: 'rgb(22, 163, 74)',
        borderWidth: 1,
        borderRadius: 4,
        maxBarThickness: 80,
        minBarLength: 10,
      }
    ]
  };

  const chartOptions = {
    responsive: true,
    maintainAspectRatio: false,
    layout: {
      padding: {
        top: 20
      }
    },
    plugins: {
      legend: { 
        position: 'top',
        labels: { padding: 20 }
      },
      tooltip: { padding: 12, titleFont: { size: 14 }, bodyFont: { size: 14 } }
    }
  };

  const scoreOptions = {
    ...chartOptions,
    scales: { 
      y: { 
        beginAtZero: true, 
        suggestedMax: 100,
        title: { display: true, text: 'Percentage (%)' } 
      } 
    }
  };

  const timeOptions = {
    ...chartOptions,
    scales: { 
      y: { 
        beginAtZero: true, 
        suggestedMax: 60,
        title: { display: true, text: 'Seconds' } 
      } 
    }
  };

  const disputeOptions = {
    ...chartOptions,
    scales: {
      x: { stacked: true },
      y: { 
        stacked: true, 
        beginAtZero: true, 
        suggestedMax: 5,
        ticks: { stepSize: 1 }, 
        title: { display: true, text: 'Count' } 
      }
    }
  };

  return (
    <div className="page-shell">
      <header className="page-header">
        <div className="page-header__inner sm:px-6 lg:px-8 flex justify-between items-center">
          <div className="flex items-center gap-4">
            <Link to="/admin" className="text-gray-500 hover:text-gray-900 transition-colors">
              <ArrowLeft className="w-6 h-6" />
            </Link>
            <div>
              <h1 className="text-2xl font-bold text-gray-900">Quiz Analytics</h1>
              <p className="text-gray-600">Deep dive into platform engagement and performance.</p>
            </div>
          </div>
          <NotificationBell />
        </div>
      </header>

      <main className="page-main sm:px-6 lg:px-8">
        {loading ? (
          <p className="text-gray-500">Loading analytics...</p>
        ) : (
          <div className="space-y-8">
            
            {/* CHART 1: Average Score % per Quiz */}
            <div className="card">
              <div className="flex items-center gap-2 mb-6">
                <BrainCircuit className="w-5 h-5 text-blue-600" />
                <h2 className="text-xl font-bold">Average Score by Active Quiz</h2>
              </div>
              <div className="h-80 w-full relative">
                {validPerformance.length > 0 ? (
                  <Bar data={scoreData} options={scoreOptions} />
                ) : (
                  <p className="text-gray-500 text-center pt-20">No active quiz data available yet.</p>
                )}
              </div>
            </div>

            {/* CHART 2: Average Time Taken per Quiz */}
            <div className="card">
              <div className="flex items-center gap-2 mb-6">
                <Clock className="w-5 h-5 text-green-600" />
                <h2 className="text-xl font-bold">Average Time Taken per Quiz (Seconds)</h2>
              </div>
              <div className="h-80 w-full relative">
                {validPerformance.length > 0 ? (
                  <Bar data={timeData} options={timeOptions} />
                ) : (
                  <p className="text-gray-500 text-center pt-20">No active quiz data available yet.</p>
                )}
              </div>
            </div>

            {/* CHART 3: Dispute Distribution */}
            <div className="card">
              <div className="flex items-center gap-2 mb-6">
                <AlertTriangle className="w-5 h-5 text-yellow-600" />
                <h2 className="text-xl font-bold">Disputes Identified by Quiz</h2>
              </div>
              <div className="h-80 w-full relative">
                {validPerformance.length > 0 ? (
                  validDisputes.length > 0 ? (
                    <Bar data={disputeData} options={disputeOptions} />
                  ) : (
                    <p className="text-gray-500 text-center pt-20">No disputes have been submitted yet.</p>
                  )
                ) : (
                  <p className="text-gray-500 text-center pt-20">No active quiz data available yet.</p>
                )}
              </div>
            </div>

          </div>
        )}
      </main>
    </div>
  );
};

export default AdminAnalytics;