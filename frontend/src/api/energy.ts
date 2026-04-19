import axiosInstance from './index'

export interface PUEInput {
  name?: string
  it_load: number
  cooling_power: number
  power_distribution: number
  auxiliary: number
}

export interface PUEResult {
  pue: number
  dcie_percent: number
  total_power: number
  rating: string
  rating_color: string
  breakdown: Record<string, number>
  suggestions: string[]
  benchmark: Record<string, number>
}

export interface CoolingInput {
  it_load_kw: number
  location: string
  budget_million_cny?: number
}

export interface CoolingScheme {
  scheme_name: string
  pue_contribution: number
  capex_per_kw: number
  opex_annual_cny: number
  tco_5yr: number
  suitability_score: number
  pros: string[]
  cons: string[]
  recommended: boolean
}

export interface CoolingCompareResult {
  schemes: CoolingScheme[]
  recommended_scheme: string
  recommendation_reason: string
}

export interface CarbonInput {
  name?: string
  annual_kwh: number
  region: string
  pv_capacity_kw?: number
}

export interface CarbonResult {
  annual_kwh: number
  region: string
  emission_factor: number
  gross_carbon_tons: number
  pv_annual_kwh: number
  pv_reduction_tons: number
  net_carbon_tons: number
  carbon_intensity: number
  equivalent_trees: number
  equivalent_cars: number
  reduction_potential: Record<string, number>
}

export const energyApi = {
  calculatePUE: (data: PUEInput) =>
    axiosInstance.post<PUEResult>('/energy/pue/calculate', data),
  getPUEHistory: () => axiosInstance.get('/energy/pue/history'),
  compareCooling: (data: CoolingInput) =>
    axiosInstance.post<CoolingCompareResult>('/energy/cooling/compare', data),
  estimateCarbon: (data: CarbonInput) =>
    axiosInstance.post<CarbonResult>('/energy/carbon/estimate', data),
}
