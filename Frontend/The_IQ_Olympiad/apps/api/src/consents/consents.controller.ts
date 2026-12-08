import { Body, Controller, Get, Param, Post, Req } from '@nestjs/common';
import type { Request } from 'express';

import {
  CurrentUser,
  type AuthUser,
} from '../common/decorators/current-user.decorator.js';
import { Public } from '../common/decorators/public.decorator.js';
import { Roles } from '../common/decorators/roles.decorator.js';
import { UserRole } from '../common/enums/user-role.enum.js';
import { ConsentsService, type RequestMeta } from './consents.service.js';
import { ConsentDecisionDto } from './dto/consent-decision.dto.js';

function metaFrom(request: Request): RequestMeta {
  return {
    ip: request.ip,
    userAgent: request.get('user-agent') ?? undefined,
  };
}

@Controller()
export class ConsentsController {
  constructor(private readonly consentsService: ConsentsService) {}

  /** Student: current parental-consent state for the dashboard. */
  @Roles(UserRole.STUDENT)
  @Get('students/me/consent')
  getMyConsent(@CurrentUser() user: AuthUser) {
    return this.consentsService.getStudentConsent(user.userId);
  }

  /** Student: (re)send the consent / manage link to the guardian. */
  @Roles(UserRole.STUDENT)
  @Post('students/me/consent/send-link')
  sendLink(@CurrentUser() user: AuthUser, @Req() request: Request) {
    return this.consentsService.sendLink(user.userId, metaFrom(request));
  }

  /**
   * Guardian (no account): the secret link token is the credential. It is
   * only ever delivered to the guardian contact on the student's profile.
   */
  @Public()
  @Get('consents/:token')
  getByToken(@Param('token') token: string) {
    return this.consentsService.getPublicView(token);
  }

  @Public()
  @Post('consents/:token/decision')
  decide(
    @Param('token') token: string,
    @Body() dto: ConsentDecisionDto,
    @Req() request: Request,
  ) {
    return this.consentsService.decide(
      token,
      dto.action,
      dto.confirmGuardian,
      metaFrom(request),
    );
  }
}
