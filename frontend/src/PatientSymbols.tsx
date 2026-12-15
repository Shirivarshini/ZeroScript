import type { components } from './types/api'

type Instruction = components['schemas']['PatientInstruction']

export function TimeSymbol({ time }: { time: Instruction['time_period'] }) {
  return <svg viewBox="0 0 120 90" aria-hidden="true" className="patient-symbol">
    <rect x="2" y="2" width="116" height="86" rx="20" fill={time === 'night' ? '#dce3f6' : time === 'morning' ? '#fbe8c7' : '#e1f1e6'}/>
    {time === 'night' ? <><path d="M73 17a27 27 0 1 0 22 42A29 29 0 0 1 73 17Z" fill="#475b91" stroke="#34466f" strokeWidth="3"/><path d="m34 18 2 6 6 2-6 2-2 6-2-6-6-2 6-2Zm59 0 2 4 4 2-4 2-2 4-2-4-4-2 4-2Z" fill="#52679a"/></> : time === 'morning' ? <>
      <g stroke="#b86422" strokeWidth="4" strokeLinecap="round"><path d="M60 12v8m-25 0 6 7m44-7-6 7M20 37l9 3m71-3-9 3"/><path d="M20 59h80"/></g><path d="M37 58a23 23 0 0 1 46 0Z" fill="#e89b40" stroke="#b86422" strokeWidth="3"/><path d="M29 69h62" stroke="#b86422" strokeWidth="4" strokeLinecap="round"/>
    </> : <><g stroke="#a26821" strokeWidth="4" strokeLinecap="round"><path d="M60 9v9m0 54v9M24 45h9m54 0h9M34 19l7 7m38 38 7 7M86 19l-7 7M41 64l-7 7"/></g><circle cx="60" cy="45" r="21" fill="#edb448" stroke="#a26821" strokeWidth="3"/></>}
  </svg>
}

export function DoseSymbol({ quantity, unit }: { quantity: number; unit: Instruction['unit'] }) {
  const count = Math.max(0, Math.min(quantity, 2))
  return <svg viewBox="0 0 120 90" aria-hidden="true" className="patient-symbol">
    <rect x="2" y="2" width="116" height="86" rx="20" fill="#e4f1ed"/>
    {Array.from({ length: count }, (_, index) => <g key={index} transform={`translate(${count === 1 ? 60 : 38 + index * 44} 45) rotate(-32)`}>
      {unit === 'tablet' ? <><circle r="19" fill="#fffdf5" stroke="#397464" strokeWidth="3"/><path d="M-13 0h26" stroke="#397464" strokeWidth="3" strokeLinecap="round"/></> : <><rect x="-12" y="-23" width="24" height="46" rx="12" fill="#fffdf5" stroke="#397464" strokeWidth="3"/><path d="M-11 0v-11a11 11 0 0 1 22 0V0Z" fill="#64a892"/><path d="M-12 0h24" stroke="#397464" strokeWidth="3"/></>}
    </g>)}
  </svg>
}

export function MealSymbol({ relation }: { relation: Instruction['meal_relation'] }) {
  if (relation === 'unspecified' || relation === 'needs_review') return null
  const plate = (x: number) => <g transform={`translate(${x} 42)`}><circle r="17" fill="#fffaf0" stroke="#986a3e" strokeWidth="3"/><circle r="10" fill="#e9b76e" stroke="#b37d43" strokeWidth="2"/><path d="M-7-20v-7m4 7v-7m4 7v-7m-4 7v13m25-20v20" stroke="#986a3e" strokeWidth="2.5" strokeLinecap="round"/></g>
  const pill = (x: number) => <g transform={`translate(${x} 42) rotate(-30)`}><rect x="-8" y="-15" width="16" height="30" rx="8" fill="#fefbf1" stroke="#397464" strokeWidth="2.5"/><path d="M-8 0h16" stroke="#397464" strokeWidth="2.5"/></g>
  return <svg viewBox="0 0 120 90" aria-hidden="true" className="patient-symbol"><rect x="2" y="2" width="116" height="86" rx="20" fill="#f6e9d9"/>
    {relation === 'with_food' ? <>{plate(54)}{pill(86)}</> : <>{relation === 'before_food' ? <>{pill(27)}{plate(91)}</> : <>{plate(29)}{pill(93)}</>}<path d="M48 42h23m-7-7 7 7-7 7" fill="none" stroke="#865b38" strokeWidth="3" strokeLinecap="round" strokeLinejoin="round"/></>}
  </svg>
}
