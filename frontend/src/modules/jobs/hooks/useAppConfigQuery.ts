import { useQuery } from '@tanstack/react-query';

import { fetchAppConfig } from '../../../common/api/config/config.service';

export const appConfigQueryKey = ['config'] as const;

export function useAppConfigQuery() {
  return useQuery({
    queryKey: appConfigQueryKey,
    queryFn: fetchAppConfig,
    staleTime: Infinity,
  });
}
