export interface Manifiesto {
  id: number
  archivo_original: string | null
  manifiesto_no: string | null
  nit_empresa: string | null
  empresa: string | null
  autorizacion: string | null
  fecha_expedicion: string | null
  origen: string | null
  destino: string | null
  valor_total: number | null
  valor_anticipo: number | null
  valor_neto: number | null
  saldo_a_pagar: number | null
  placa: string | null
  conductor: string | null
  titular: string | null
  soat_compania: string | null
  soat_poliza: string | null
  soat_vencimiento: string | null
  creado_en: string
}

export type ManifiestoEditable = Partial<Omit<Manifiesto, 'id' | 'creado_en'>>

export interface ManifiestoFilters {
  desde?: string
  hasta?: string
  placa?: string
  conductor?: string
}

export interface ReportRow {
  grupo: string
  viajes: number
  valor_total: number
  valor_anticipo: number
}

export interface ReportResponse {
  por_conductor: ReportRow[]
  por_placa: ReportRow[]
}

export interface DuplicateInfo {
  message: string
  existing_id: number
  fecha_expedicion: string | null
  empresa: string | null
  nuevos_campos: ManifiestoEditable
}

export interface SoatAlerta {
  placa: string
  soat_compania: string | null
  soat_poliza: string | null
  soat_vencimiento: string
  dias_restantes: number
}
