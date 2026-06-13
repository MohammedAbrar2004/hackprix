import { useState, useEffect, useCallback } from 'react';
import KPIStrip from './components/KPIStrip';
import RosterView from './components/RosterView';
import DecisionPanel from './components/DecisionPanel';
import FloatingActions from './components/FloatingActions';

const today = new Date().toISOString().split('T')[0];

export default function App() {
  const [selectedDate, setSelectedDate] = useState(today);
  const [rosterData, setRosterData] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [summary, setSummary] = useState(null);
  const [shiftRequirements, setShiftRequirements] = useState([]);

  const fetchSummary = useCallback(async () => {
    try {
      const res = await fetch('/api/summary');
      if (res.ok) setSummary(await res.json());
    } catch (err) {
      console.error('Summary fetch error:', err);
    }
  }, []);

  const fetchRoster = useCallback(async (date) => {
    try {
      const res = await fetch(`/api/roster/${date}`);
      if (res.ok) {
        setRosterData(await res.json());
      } else {
        setRosterData(null);
      }
    } catch (err) {
      console.error('Roster fetch error:', err);
      setRosterData(null);
    }
  }, []);

  const fetchShiftRequirements = useCallback(async (date) => {
    try {
      const res = await fetch(`/api/roster/requirements/${date}`);
      if (res.ok) {
        const data = await res.json();
        setShiftRequirements(data.requirements || []);
      } else {
        setShiftRequirements([]);
      }
    } catch (err) {
      console.error('Shift requirements fetch error:', err);
      setShiftRequirements([]);
    }
  }, []);

  // Fetch KPI summary once on mount
  useEffect(() => {
    fetchSummary();
  }, [fetchSummary]);

  // Re-fetch roster + requirements whenever selected date changes
  useEffect(() => {
    setRosterData(null);
    setError(null);
    fetchRoster(selectedDate);
    fetchShiftRequirements(selectedDate);
  }, [selectedDate, fetchRoster, fetchShiftRequirements]);

  const handleGenerate = async () => {
    setLoading(true);
    setError(null);

    try {
      const genRes = await fetch(`/api/roster/generate/${selectedDate}`);
      const genData = await genRes.json();

      if (!genRes.ok) {
        throw new Error(genData.message || 'Generation failed');
      }

      // Refresh roster display and KPI summary after generation
      await fetchRoster(selectedDate);
      await fetchSummary();
    } catch (err) {
      console.error(err);
      setError(err.message);
      setRosterData(null);
    } finally {
      setLoading(false);
    }
  };

  // Refresh KPIs and shift requirements after a successful upload
  const handleUploadSuccess = useCallback(async () => {
    await fetchSummary();
    await fetchShiftRequirements(selectedDate);
  }, [fetchSummary, fetchShiftRequirements, selectedDate]);

  const totalRequired = shiftRequirements.reduce((sum, r) => sum + r.required_count, 0);

  return (
    <div className="min-h-screen bg-[#282631]">

      {/* Header */}
      <header className="bg-[#2f2d3a] border-b border-[#3a3847] px-6 py-4">
        <h1 className="text-xl font-bold text-[#E3AA0D]">
          HiveNet HR Dashboard
        </h1>
        <p className="text-sm text-gray-400">
          Shift Scheduling System
        </p>
      </header>

      <div className="px-6 py-5 space-y-4">
        <KPIStrip
          totalEmployees={summary?.totalEmployees ?? null}
          onLeaveToday={summary?.onLeaveToday ?? null}
          pendingLeaves={summary?.pendingLeaves ?? null}
          shortfall={summary?.shiftShortfall ?? null}
        />

        <div className="flex gap-4 items-start">
          <RosterView
            selectedDate={selectedDate}
            setSelectedDate={setSelectedDate}
            rosterData={rosterData}
            loading={loading}
            onGenerate={handleGenerate}
            totalRequired={totalRequired}
          />

          <DecisionPanel
            selectedDate={selectedDate}
            rosterData={rosterData}
            error={error}
            loading={loading}
            onGenerate={handleGenerate}
            shiftRequirements={shiftRequirements}
          />
        </div>
      </div>

      <FloatingActions onUploadSuccess={handleUploadSuccess} />
    </div>
  );
}
