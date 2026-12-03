package cn.aiditto.ditto;

import org.springframework.stereotype.Component;

import java.util.concurrent.CountDownLatch;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.atomic.AtomicLong;

/** Test hold for a dispatched stub call, and counters that are not provider invoices. */
@Component
public class DittoRuntimeHooks {
    private final AtomicLong providerTransportAttempts = new AtomicLong();
    private final AtomicLong stubExchanges = new AtomicLong();
    private final AtomicLong deterministicTurns = new AtomicLong();
    private volatile CountDownLatch entered;
    private volatile CountDownLatch release;
    private volatile String stubRawJson;
    private volatile boolean failCommitOnce;

    public long providerTransportAttempts() {
        return providerTransportAttempts.get();
    }

    public long stubExchanges() {
        return stubExchanges.get();
    }

    public long deterministicTurns() {
        return deterministicTurns.get();
    }

    public void markProviderTransportAttempt() {
        providerTransportAttempts.incrementAndGet();
    }

    public void markStub() {
        stubExchanges.incrementAndGet();
    }

    public void markDeterministic() {
        deterministicTurns.incrementAndGet();
    }

    public void armHold() {
        entered = new CountDownLatch(1);
        release = new CountDownLatch(1);
    }

    public boolean awaitEntered(long seconds) throws InterruptedException {
        CountDownLatch latch = entered;
        if (latch == null) return false;
        return latch.await(seconds, TimeUnit.SECONDS);
    }

    public void releaseHold() {
        CountDownLatch latch = release;
        if (latch != null) latch.countDown();
    }

    public void clearHold() {
        entered = null;
        release = null;
    }

    public void checkpoint() {
        CountDownLatch in = entered;
        CountDownLatch out = release;
        if (in == null || out == null) return;
        in.countDown();
        try {
            if (!out.await(30, TimeUnit.SECONDS)) {
                throw new IllegalStateException("ditto hold timed out");
            }
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
            throw new IllegalStateException("ditto hold interrupted");
        }
    }

    public void setStubRawJson(String json) {
        this.stubRawJson = json;
    }

    public String consumeStubRawJson() {
        String value = stubRawJson;
        stubRawJson = null;
        return value;
    }

    public void armFailCommitOnce() {
        failCommitOnce = true;
    }

    public boolean consumeFailCommit() {
        if (!failCommitOnce) return false;
        failCommitOnce = false;
        return true;
    }
}
