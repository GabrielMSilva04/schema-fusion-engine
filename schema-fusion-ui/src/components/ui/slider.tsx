import { type ChangeEvent } from 'react'

interface SliderProps {
  readonly min: number
  readonly max: number
  readonly step: number
  readonly value: number
  readonly onChange: (value: number) => void
  readonly disabled?: boolean
  readonly className?: string
}

export function Slider({ min, max, step, value, onChange, disabled = false, className = '' }: SliderProps) {
  const percentage = ((value - min) / (max - min)) * 100

  const handleChange = (e: ChangeEvent<HTMLInputElement>) => {
    onChange(Number.parseFloat(e.target.value))
  }

  return (
    <input
      type="range"
      min={min}
      max={max}
      step={step}
      value={value}
      onChange={handleChange}
      disabled={disabled}
      className={`w-full h-2 rounded-lg appearance-none cursor-pointer ${disabled ? 'opacity-50 cursor-not-allowed' : ''} ${className}`}
      style={{
        background: `linear-gradient(to right, rgb(168 85 247) 0%, rgb(168 85 247) ${percentage}%, rgb(203 213 225) ${percentage}%, rgb(203 213 225) 100%)`,
      }}
    />
  )
}
