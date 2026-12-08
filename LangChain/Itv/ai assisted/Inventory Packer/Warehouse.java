/** Read this first. */

import java.util.ArrayList;
import java.util.List;

class Bin {
    public final int binId;
    public final int weightLimit;
    public final int sizeLimit;
    private List<Item> items = new ArrayList<>();

    public Bin(int binId, int weightLimit, int sizeLimit) {
        this.binId = binId;
        this.weightLimit = weightLimit;
        this.sizeLimit = sizeLimit;
    }

    public int currentWeight() {
        int sum = 0;
        for (Item item : items) {
            sum += item.weight;
        }
        return sum;
    }

    public int currentSize() {
        int sum = 0;
        for (Item item : items) {
            sum += item.size;
        }
        return sum;
    }

    public boolean canFit(Item item) {
        return currentWeight() + item.weight <= weightLimit && currentSize() + item.size <= sizeLimit;
    }

    public void addItem(Item item) {
        if (!canFit(item)) {
            throw new IllegalArgumentException("'" + item.name + "' does not fit in bin " + binId);
        }
        items.add(item);
    }

    public List<Item> getItems() {
        return new ArrayList<>(items);
    }

    public int remainingWeight() {
        return weightLimit - currentWeight();
    }

    public int remainingSize() {
        return sizeLimit - currentSize();
    }
}

public class Warehouse {
    private int weightLimit;
    private int sizeLimit;
    private List<Bin> bins = new ArrayList<>();

    public Warehouse() {
        this(15, 10);
    }

    public Warehouse(int weightLimit, int sizeLimit) {
        this.weightLimit = weightLimit;
        this.sizeLimit = sizeLimit;
    }

    public Bin createBin() {
        Bin newBin = new Bin(bins.size(), weightLimit, sizeLimit);
        bins.add(newBin);
        return newBin;
    }

    public List<Bin> getBins() {
        return new ArrayList<>(bins);
    }

    public int totalBins() {
        return bins.size();
    }

    public int totalItems() {
        int sum = 0;
        for (Bin b : bins) {
            sum += b.getItems().size();
        }
        return sum;
    }
}
