package cn.aiditto.account;

import org.springframework.stereotype.Component;

import java.util.concurrent.CountDownLatch;
import java.util.concurrent.TimeUnit;

/**
 * Test-only barrier. Armed for one user, it parks the request thread after that user's row lock
 * is held and the writes are done, and before the transaction commits. Production calls are no-ops.
 */
@Component
public class TransactionPause {
    private long userId;
    private CountDownLatch entered;
    private CountDownLatch release;

    public synchronized void arm(long userId, CountDownLatch entered, CountDownLatch release) {
        this.userId = userId;
        this.entered = entered;
        this.release = release;
    }

    public synchronized void disarm() {
        CountDownLatch pending = this.release;
        this.entered = null;
        this.release = null;
        this.userId = 0L;
        if (pending != null) pending.countDown();
    }

    public void awaitHoldingLock(long userId) {
        CountDownLatch entered;
        CountDownLatch release;
        synchronized (this) {
            if (this.entered == null || this.release == null || this.userId != userId) return;
            entered = this.entered;
            release = this.release;
            this.entered = null;
            this.release = null;
            this.userId = 0L;
        }
        entered.countDown();
        try {
            if (!release.await(20, TimeUnit.SECONDS)) {
                throw new IllegalStateException("transaction pause timed out");
            }
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
            throw new IllegalStateException("transaction pause interrupted", e);
        }
    }
}
