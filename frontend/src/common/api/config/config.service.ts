import axios from 'axios';

import { API_BASE_URL } from '../../configs/api.config';
import type { AppConfigResponse } from '../../../modules/jobs/interfaces/config.interfaces';

const client = axios.create({ baseURL: API_BASE_URL });

export async function fetchAppConfig(): Promise<AppConfigResponse> {
  const { data } = await client.get<AppConfigResponse>('/config');
  return data;
}
