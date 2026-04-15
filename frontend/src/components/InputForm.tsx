import { useState, useEffect } from 'react';
import type { FormState, IndexMode, InstanceTypeInfo } from '../types';
import { InstanceTypeSelector } from './InstanceTypeSelector';

interface InputFormProps {
  onSubmit: (form: FormState) => void;
  importedValues?: Partial<FormState> | null;
}

const initialForm: FormState = {
  indexMode: 'static',
  dataSizeGb: '',
  dailyIngestGb: '',
  retentionPeriodDays: '',
  numDataNodes: '',
  instanceType: '',
  memoryPerNodeGb: '',
  numAzs: '1',
  workloadProfile: 'balanced',
  rolloverSizeGb: '',
  rolloverAgeDays: '',
  storagePerNodeGb: '',
};

export function validateForm(form: FormState): Record<string, string> {
  const errors: Record<string, string> = {};
  const isRolling = form.indexMode === 'rolling';

  if (!isRolling) {
    const dataSize = Number(form.dataSizeGb);
    if (form.dataSizeGb.trim() === '' || isNaN(dataSize) || dataSize <= 0) {
      errors.dataSizeGb = 'Index size must be a positive number.';
    }
  } else {
    const daily = Number(form.dailyIngestGb);
    if (form.dailyIngestGb.trim() === '' || isNaN(daily) || daily <= 0) {
      errors.dailyIngestGb = 'Daily ingest volume must be a positive number.';
    }
    const retention = Number(form.retentionPeriodDays);
    if (
      form.retentionPeriodDays.trim() === '' ||
      isNaN(retention) || retention <= 0 || !Number.isInteger(retention)
    ) {
      errors.retentionPeriodDays = 'Retention period must be a positive integer.';
    }
  }

  const numNodes = Number(form.numDataNodes);
  if (
    form.numDataNodes.trim() === '' ||
    isNaN(numNodes) || numNodes <= 0 || !Number.isInteger(numNodes)
  ) {
    errors.numDataNodes = 'Number of data nodes must be a positive integer.';
  }

  if (!form.instanceType) {
    errors.instanceType = 'Please select an instance type.';
  }

  const numAzs = Number(form.numAzs);
  if (isNaN(numAzs) || numAzs < 1 || numAzs > 3 || !Number.isInteger(numAzs)) {
    errors.numAzs = 'Number of AZs must be 1, 2, or 3.';
  } else if (numNodes > 0 && Number.isInteger(numNodes) && numNodes % numAzs !== 0) {
    errors.numDataNodes = `Number of data nodes must be a multiple of ${numAzs} (AZs).`;
  }

  if (isRolling) {
    const sizeGb = form.rolloverSizeGb.trim() === '' ? NaN : Number(form.rolloverSizeGb);
    const ageDays = form.rolloverAgeDays.trim() === '' ? NaN : Number(form.rolloverAgeDays);
    if (form.rolloverSizeGb.trim() !== '' && (isNaN(sizeGb) || sizeGb <= 0)) {
      errors.rolloverSizeGb = 'Rollover size must be a positive number.';
    }
    if (form.rolloverAgeDays.trim() !== '' && (isNaN(ageDays) || ageDays <= 0 || !Number.isInteger(ageDays))) {
      errors.rolloverAgeDays = 'Rollover age must be a positive integer.';
    }
  }

  if (form.storagePerNodeGb.trim() !== '') {
    const storage = Number(form.storagePerNodeGb);
    if (isNaN(storage) || storage <= 0) {
      errors.storagePerNodeGb = 'Storage must be a positive number.';
    }
  }

  return errors;
}

export function InputForm({ onSubmit, importedValues }: InputFormProps) {
  const [form, setForm] = useState<FormState>(initialForm);
  const [errors, setErrors] = useState<Record<string, string>>({});

  // Apply imported values when they change (from _cat/indices import)
  useEffect(() => {
    if (importedValues) {
      setForm((prev) => ({ ...prev, ...importedValues }));
    }
  }, [importedValues]);
  const [instanceTypes, setInstanceTypes] = useState<Record<string, Record<string, InstanceTypeInfo[]>>>({});

  useEffect(() => {
    fetch('/api/instance-types')
      .then((res) => res.json())
      .then((data) => setInstanceTypes(data))
      .catch(() => {});
  }, []);

  const update = (field: keyof FormState, value: string | boolean) => {
    setForm((prev: FormState) => {
      const next = { ...prev, [field]: value };
      if (field === 'instanceType' && typeof value === 'string' && value) {
        for (const families of Object.values(instanceTypes)) {
          let found = false;
          for (const types of Object.values(families)) {
            const match = types.find((t: InstanceTypeInfo) => t.name === value);
            if (match) {
              next.memoryPerNodeGb = String(match.memory_gb);
              if (match.storage_gb) {
                next.storagePerNodeGb = String(match.storage_gb);
              } else {
                next.storagePerNodeGb = '';
              }
              found = true;
              break;
            }
          }
          if (found) break;
        }
      }
      if (field === 'instanceType' && !value) {
        next.memoryPerNodeGb = '';
        next.storagePerNodeGb = '';
      }
      return next;
    });
  };

  const setMode = (mode: IndexMode) => {
    setForm((prev) => ({ ...prev, indexMode: mode }));
    setErrors({});
  };

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    const validationErrors = validateForm(form);
    setErrors(validationErrors);
    if (Object.keys(validationErrors).length === 0) {
      onSubmit(form);
    }
  };

  const isRolling = form.indexMode === 'rolling';

  // Check if selected instance type has fixed NVMe storage
  const selectedHasFixedStorage = (() => {
    if (!form.instanceType) return false;
    for (const families of Object.values(instanceTypes)) {
      for (const types of Object.values(families)) {
        const match = types.find((t: InstanceTypeInfo) => t.name === form.instanceType);
        if (match) return match.storage_gb !== null;
      }
    }
    return false;
  })();

  return (
    <form className="input-form" onSubmit={handleSubmit} noValidate>
      <div className="mode-toggle">
        <button
          type="button"
          className={`mode-btn ${!isRolling ? 'mode-btn-active' : ''}`}
          onClick={() => setMode('static')}
        >
          Static Index
        </button>
        <button
          type="button"
          className={`mode-btn ${isRolling ? 'mode-btn-active' : ''}`}
          onClick={() => setMode('rolling')}
        >
          Log Analytics
        </button>
      </div>
      <p className="mode-description">
        {isRolling
          ? 'Time-series / log data with rolling indices. Specify daily ingest volume and retention.'
          : 'Fixed-size index that grows to a known size at maturity. No rollover.'}
      </p>

      {!isRolling ? (
        <div className="form-group">
          <label htmlFor="dataSizeGb">Index Size at Maturity (GB)</label>
          <input
            id="dataSizeGb"
            type="number"
            step="any"
            min="0"
            value={form.dataSizeGb}
            onChange={(e) => update('dataSizeGb', e.target.value)}
          />
          {errors.dataSizeGb && <div className="validation-error">{errors.dataSizeGb}</div>}
          <div className="form-hint">Not sure? Check the <em>Best Practices</em> tab for guidance on unknown data sizes.</div>
        </div>
      ) : (
        <>
          <div className="form-group">
            <label htmlFor="dailyIngestGb">Daily Ingest Volume (GB/day)</label>
            <input
              id="dailyIngestGb"
              type="number"
              step="any"
              min="0"
              value={form.dailyIngestGb}
              onChange={(e) => update('dailyIngestGb', e.target.value)}
            />
            {errors.dailyIngestGb && <div className="validation-error">{errors.dailyIngestGb}</div>}
            <div className="form-hint">Not sure? Check the <em>Best Practices</em> tab for guidance on unknown data sizes.</div>
          </div>
          <div className="form-group">
            <label htmlFor="retentionPeriodDays">Retention Period (days)</label>
            <input
              id="retentionPeriodDays"
              type="number"
              step="1"
              min="1"
              value={form.retentionPeriodDays}
              onChange={(e) => update('retentionPeriodDays', e.target.value)}
            />
            {errors.retentionPeriodDays && (
              <div className="validation-error">{errors.retentionPeriodDays}</div>
            )}
          </div>
        </>
      )}

      <div className="form-row">
        <div className="form-group">
          <label htmlFor="numDataNodes">Number of Data Nodes</label>
          <input
            id="numDataNodes"
            type="number"
            step="1"
            min="1"
            value={form.numDataNodes}
            onChange={(e) => update('numDataNodes', e.target.value)}
          />
          {errors.numDataNodes && <div className="validation-error">{errors.numDataNodes}</div>}
        </div>
        <div className="form-group">
          <label htmlFor="numAzs">Number of AZs</label>
          <select
            id="numAzs"
            value={form.numAzs}
            onChange={(e) => update('numAzs', e.target.value)}
          >
            <option value="1">1 AZ</option>
            <option value="2">2 AZs</option>
            <option value="3">3 AZs</option>
          </select>
          {errors.numAzs && <div className="validation-error">{errors.numAzs}</div>}
        </div>
      </div>

      <div className="form-group">
        <InstanceTypeSelector
          value={form.instanceType}
          onChange={(v) => update('instanceType', v)}
          instanceTypes={instanceTypes}
          required
        />
        {errors.instanceType && <div className="validation-error">{errors.instanceType}</div>}
        {form.instanceType && form.memoryPerNodeGb && (
          <div className="field-hint">
            {form.memoryPerNodeGb} GB memory · {Math.min(parseFloat(form.memoryPerNodeGb) / 2, 32).toFixed(1)} GB JVM heap
          </div>
        )}
      </div>

      <div className="form-group">
        <label htmlFor="storagePerNodeGb">
          {selectedHasFixedStorage ? 'Instance Storage per Node (GB)' : 'EBS Storage per Node (GB) — optional'}
        </label>
        <input
          id="storagePerNodeGb"
          type="number"
          step="any"
          min="0"
          placeholder={selectedHasFixedStorage ? '' : 'e.g. 500'}
          value={form.storagePerNodeGb}
          onChange={(e) => update('storagePerNodeGb', e.target.value)}
          disabled={selectedHasFixedStorage}
        />
        <div className="field-hint">
          {selectedHasFixedStorage
            ? 'Fixed NVMe storage — auto-filled from instance type'
            : 'For accurate storage capacity warnings'}
        </div>
        {errors.storagePerNodeGb && (
          <div className="validation-error">{errors.storagePerNodeGb}</div>
        )}
      </div>

      <div className="form-group">
        <label htmlFor="workloadProfile">Workload Profile</label>
        <select
          id="workloadProfile"
          value={form.workloadProfile}
          onChange={(e) => update('workloadProfile', e.target.value as FormState['workloadProfile'])}
        >
          <option value="balanced">Balanced</option>
          <option value="read-heavy">Read-Heavy</option>
          <option value="write-heavy">Write-Heavy</option>
        </select>
      </div>

      {isRolling && (
        <div className="rollover-fields">
          <p className="rollover-fields-label">Rollover Thresholds (optional — leave blank for auto-suggestion)</p>
          <div className="form-row">
            <div className="form-group">
              <label htmlFor="rolloverSizeGb">Size Threshold (GB)</label>
              <input
                id="rolloverSizeGb"
                type="number"
                step="any"
                min="0"
                value={form.rolloverSizeGb}
                onChange={(e) => update('rolloverSizeGb', e.target.value)}
              />
              {errors.rolloverSizeGb && <div className="validation-error">{errors.rolloverSizeGb}</div>}
            </div>
            <div className="form-group">
              <label htmlFor="rolloverAgeDays">Age Threshold (days)</label>
              <input
                id="rolloverAgeDays"
                type="number"
                step="1"
                min="1"
                value={form.rolloverAgeDays}
                onChange={(e) => update('rolloverAgeDays', e.target.value)}
              />
              {errors.rolloverAgeDays && <div className="validation-error">{errors.rolloverAgeDays}</div>}
            </div>
          </div>
        </div>
      )}

      <button type="submit" className="submit-btn">
        Calculate
      </button>
    </form>
  );
}
