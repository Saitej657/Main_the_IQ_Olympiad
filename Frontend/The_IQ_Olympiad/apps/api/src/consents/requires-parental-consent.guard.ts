import {
  CanActivate,
  ExecutionContext,
  Injectable,
  SetMetadata,
} from '@nestjs/common';
import { Reflector } from '@nestjs/core';

import type { AuthUser } from '../common/decorators/current-user.decorator.js';
import { UserRole } from '../common/enums/user-role.enum.js';
import { ConsentsService } from './consents.service.js';

export const REQUIRES_PARENTAL_CONSENT_KEY = 'requiresParentalConsent';

/** Block students under 18 unless their guardian has granted consent. */
export const RequiresParentalConsent = () =>
  SetMetadata(REQUIRES_PARENTAL_CONSENT_KEY, true);

/**
 * Registered as a global guard; it runs after JWT auth (module order) and
 * only acts on routes tagged with @RequiresParentalConsent().
 */
@Injectable()
export class ParentalConsentGuard implements CanActivate {
  constructor(
    private readonly reflector: Reflector,
    private readonly consentsService: ConsentsService,
  ) {}

  async canActivate(context: ExecutionContext): Promise<boolean> {
    const required = this.reflector.getAllAndOverride<boolean>(
      REQUIRES_PARENTAL_CONSENT_KEY,
      [context.getHandler(), context.getClass()],
    );
    if (!required) {
      return true;
    }

    const user = context
      .switchToHttp()
      .getRequest<{ user?: AuthUser }>().user;
    if (!user?.roles?.includes(UserRole.STUDENT)) {
      return true;
    }

    await this.consentsService.assertConsent(user.userId);
    return true;
  }
}
