import { useState, useEffect } from 'react';
import type { InstanceTypeInfo } from '../types';

type InstanceData = Record<string, Record<string, InstanceTypeInfo[]>>;

interface InstanceTypeSelectorProps {
  value: string;
  onChange: (instanceType: string) => void;
  instanceTypes: InstanceData;
  required?: boolean;
}

export function InstanceTypeSelector({ value, onChange, instanceTypes, required }: InstanceTypeSelectorProps) {
  const categories = Object.keys(instanceTypes);

  // Derive current selections from the value
  const [selectedCategory, setSelectedCategory] = useState('');
  const [selectedGeneration, setSelectedGeneration] = useState('');

  // When value changes externally (e.g., reset), sync the dropdowns
  useEffect(() => {
    if (!value) {
      setSelectedCategory('');
      setSelectedGeneration('');
      return;
    }
    // Find which category and generation this instance belongs to
    for (const [cat, families] of Object.entries(instanceTypes)) {
      for (const [gen, types] of Object.entries(families)) {
        if (types.some((t) => t.name === value)) {
          setSelectedCategory(cat);
          setSelectedGeneration(gen);
          return;
        }
      }
    }
  }, [value, instanceTypes]);

  const generations = selectedCategory ? Object.keys(instanceTypes[selectedCategory] || {}) : [];
  const instances = selectedCategory && selectedGeneration
    ? instanceTypes[selectedCategory]?.[selectedGeneration] || []
    : [];

  const handleCategoryChange = (cat: string) => {
    setSelectedCategory(cat);
    setSelectedGeneration('');
    onChange(''); // clear instance selection
  };

  const handleGenerationChange = (gen: string) => {
    setSelectedGeneration(gen);
    onChange(''); // clear instance selection
  };

  return (
    <div className="instance-selector">
      <div className="instance-selector-row">
        <div className="form-group instance-selector-field">
          <label>Instance Family</label>
          <select value={selectedCategory} onChange={(e) => handleCategoryChange(e.target.value)} required={required}>
            <option value="">-- Family --</option>
            {categories.map((cat) => (
              <option key={cat} value={cat}>{cat}</option>
            ))}
          </select>
        </div>
        <div className="form-group instance-selector-field">
          <label>Generation</label>
          <select
            value={selectedGeneration}
            onChange={(e) => handleGenerationChange(e.target.value)}
            disabled={!selectedCategory}
            required={required}
          >
            <option value="">-- Generation --</option>
            {generations.map((gen) => (
              <option key={gen} value={gen}>{gen}</option>
            ))}
          </select>
        </div>
        <div className="form-group instance-selector-field">
          <label>Instance Size</label>
          <select
            value={value}
            onChange={(e) => onChange(e.target.value)}
            disabled={!selectedGeneration}
            required={required}
          >
            <option value="">-- Size --</option>
            {instances.map((t) => (
              <option key={t.name} value={t.name}>
                {t.name.split('.').slice(1).join('.')} ({t.memory_gb} GB, {t.vcpus} vCPU{t.vcpus > 1 ? 's' : ''})
              </option>
            ))}
          </select>
        </div>
      </div>
    </div>
  );
}
