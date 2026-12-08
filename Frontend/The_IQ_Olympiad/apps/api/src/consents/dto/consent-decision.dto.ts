import { IsBoolean, IsIn, IsOptional } from 'class-validator';

export const CONSENT_ACTIONS = ['GRANT', 'DECLINE', 'WITHDRAW'] as const;

export class ConsentDecisionDto {
  @IsIn(CONSENT_ACTIONS)
  action: (typeof CONSENT_ACTIONS)[number];

  /** Required to be `true` for GRANT: "I am the parent / legal guardian". */
  @IsOptional()
  @IsBoolean()
  confirmGuardian?: boolean;
}
