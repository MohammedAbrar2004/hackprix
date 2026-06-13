import { useState } from 'react';

export default function FileUploader({ type, endpoint, title, onSuccess }) {
  const [file, setFile] = useState(null);
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState(null);
  const [error, setError] = useState(null);

  const handleUpload = async () => {
    if (!file) return;

    setLoading(true);
    setResult(null);
    setError(null);

    try {
      const formData = new FormData();
      formData.append('file', file);

      const res = await fetch(endpoint, {
        method: 'POST',
        body: formData,
      });

      const data = await res.json();

      if (!res.ok) {
        throw new Error(data.message || 'Upload failed');
      }

      setResult(data);
      setFile(null);
      if (onSuccess) onSuccess();
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  // ── Normalise field names ──────────────────────────────────────────────────
  // Employee upload:  validationFailed / duplicatesSkipped / skippedRows
  // Shift upload:     failed           / duplicates         / duplicateRows
  const validationFailed  = result?.validationFailed  ?? result?.failed      ?? 0;
  const duplicatesSkipped = result?.duplicatesSkipped ?? result?.duplicates  ?? 0;
  const skippedRows       = result?.skippedRows       ?? result?.duplicateRows ?? [];
  const invalidRowsList   = result?.invalidRows       ?? [];

  return (
    <div className="bg-[#2f2d3a] border border-[#3a3847] p-4 rounded-xl space-y-3">

      <h3 className="text-[#E3AA0D] font-semibold">{title}</h3>

      <input
        type="file"
        accept=".xlsx,.xls,.csv"
        onChange={(e) => {
          setFile(e.target.files[0]);
          setResult(null);
          setError(null);
        }}
        className="text-sm text-gray-300"
      />

      <button
        onClick={handleUpload}
        disabled={!file || loading}
        className="bg-[#E3AA0D] text-[#282631] px-3 py-1 rounded-lg text-sm font-semibold
                   disabled:opacity-50"
      >
        {loading ? 'Uploading...' : 'Upload'}
      </button>

      {/* Top-level error */}
      {error && (
        <p className="text-xs text-red-400">{error}</p>
      )}

      {/* Success summary */}
      {result && (
        <div className="space-y-1.5">
          <p className="text-xs text-green-400 font-semibold">Upload complete</p>

          <div className="grid grid-cols-2 gap-x-4 gap-y-0.5 text-xs">
            <span className="text-gray-400">Total rows</span>
            <span className="text-gray-200">{result.total}</span>

            <span className="text-gray-400">Inserted</span>
            <span className="text-green-400">{result.inserted}</span>

            {validationFailed > 0 && (
              <>
                <span className="text-gray-400">Invalid rows</span>
                <span className="text-red-400">{validationFailed}</span>
              </>
            )}

            {duplicatesSkipped > 0 && (
              <>
                <span className="text-gray-400">Duplicates skipped</span>
                <span className="text-yellow-400">{duplicatesSkipped}</span>
              </>
            )}
          </div>

          {/* Validation error details */}
          {invalidRowsList.length > 0 && (
            <div className="mt-1 space-y-1 max-h-24 overflow-y-auto">
              {invalidRowsList.map((r) => (
                <p key={r.excelRow} className="text-xs text-red-300">
                  Row {r.excelRow}: {r.errors.join(', ')}
                </p>
              ))}
            </div>
          )}

          {/* Duplicate / skip details */}
          {skippedRows.length > 0 && (
            <div className="mt-1 space-y-1 max-h-24 overflow-y-auto">
              {skippedRows.map((r, i) => (
                <p key={i} className="text-xs text-yellow-300">
                  Row {r.excelRow}: {r.reason}
                </p>
              ))}
            </div>
          )}
        </div>
      )}
    </div>
  );
}
