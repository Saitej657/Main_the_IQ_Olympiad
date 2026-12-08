import {
  Injectable,
  Logger,
  ServiceUnavailableException,
} from '@nestjs/common';

export type ConsentLinkMessage = {
  guardianName: string;
  studentName: string;
  link: string;
  expiresAt: Date;
  phone?: string;
  email?: string;
};

/**
 * Delivery channel for consent links (SMS/email). Bind a real implementation
 * to this class in ConsentsModule (`{ provide: ConsentNotifier, useClass }`).
 */
export abstract class ConsentNotifier {
  abstract sendConsentLink(message: ConsentLinkMessage): Promise<void>;
}

/**
 * Development fallback: logs the link. In production it refuses to run, since
 * logging a consent link would let anyone with log access consent on a
 * guardian's behalf.
 */
@Injectable()
export class LoggingConsentNotifier extends ConsentNotifier {
  private readonly logger = new Logger(LoggingConsentNotifier.name);

  async sendConsentLink(message: ConsentLinkMessage): Promise<void> {
    if (process.env.NODE_ENV === 'production') {
      this.logger.error(
        'No consent delivery provider is configured (SMS/email). Bind a ConsentNotifier implementation.',
      );
      throw new ServiceUnavailableException(
        'Consent delivery is not available right now. Please try again later.',
      );
    }

    this.logger.log(
      `[DEV] Consent link for ${message.guardianName} (student ${message.studentName}): ${message.link}`,
    );
  }
}
