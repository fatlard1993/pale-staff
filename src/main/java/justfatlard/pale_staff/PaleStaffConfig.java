package justfatlard.pale_staff;

import com.google.gson.Gson;
import com.google.gson.GsonBuilder;
import net.fabricmc.loader.api.FabricLoader;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

import java.io.IOException;
import java.io.Reader;
import java.nio.file.AtomicMoveNotSupportedException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.StandardCopyOption;

/** {@code config/pale-staff.json}, written with its defaults on first run. */
public final class PaleStaffConfig {
	private static final Logger LOGGER = LoggerFactory.getLogger(PaleStaff.MOD_ID);
	private static final Gson GSON = new GsonBuilder().setPrettyPrinting().create();
	private static final Path PATH = FabricLoader.getInstance().getConfigDir().resolve("pale-staff.json");

	/** Per pale oak leaf that comes down inside a pale garden, broken or decayed. One in 2500. */
	public float leafChance = 0.0004F;
	/** Per creaking killed by a player, which for one bound to a heart means breaking the heart. */
	public float creakingChance = 0.05F;
	/** Added to {@link #creakingChance} per level of Looting. */
	public float creakingLootingBonus = 0.02F;
	/** Casts each ingredient crafted in fills. */
	public int chargesPerIngredient = 4;
	/** The share of its potion's duration one cast of a brewing ingredient carries. */
	public float castShareOfPotion = 0.25F;
	/** That a golden dandelion bolt turns a hostile mob gentle. Potency adds 0.15 per level. */
	public float bloomConversionChance = 0.25F;
	/** Casts an unenchanted staff holds. Reservoir adds half of this per level. */
	public int baseCapacity = 16;

	/**
	 * The file is there and could not be read. The mod then runs on its defaults, and nothing is
	 * written over the file until a setting is changed on purpose. Never saved: transient.
	 */
	private transient boolean unreadable;

	public static PaleStaffConfig load() {
		PaleStaffConfig config = new PaleStaffConfig();
		// "Not known to be missing" rather than "known to be there": reading it is what finds out
		// whether a file the game may not look at can be read.
		if (!Files.notExists(PATH)) {
			try (Reader reader = Files.newBufferedReader(PATH)) {
				PaleStaffConfig read = GSON.fromJson(reader, PaleStaffConfig.class);
				// An empty file reads as null: emptied by hand, and what it held is not known.
				if (read == null) throw new IOException("it is empty");
				config = read;
			} catch (IOException | RuntimeException e) {
				return unreadable(e);
			}
		}
		config.chargesPerIngredient = Math.max(1, config.chargesPerIngredient);
		config.baseCapacity = Math.max(1, config.baseCapacity);
		config.save();
		return config;
	}

	/**
	 * A file that will not read. Saving the defaults over it lost every setting in it to one typo;
	 * now it is copied aside to {@code .bad}, left where it is, and the defaults are kept in memory.
	 */
	private static PaleStaffConfig unreadable(Exception why) {
		Path aside = PATH.resolveSibling(PATH.getFileName() + ".bad");
		try {
			Files.copy(PATH, aside, StandardCopyOption.REPLACE_EXISTING);
		} catch (IOException | RuntimeException e) {
			LOGGER.error("[pale-staff] Could not copy {} aside to {}: {}", PATH, aside, e.toString());
		}
		LOGGER.error("[pale-staff] {} could not be read ({}). Running on the defaults; nothing will be written over"
			+ " the file until a setting is changed in the mod menu. Fix it and restart to have it back; a copy is at {}",
			PATH, why.toString(), aside);
		PaleStaffConfig defaults = new PaleStaffConfig();
		defaults.unreadable = true;
		return defaults;
	}

	public void save() {
		if (unreadable) {
			// Only ever reached from a setting changed on purpose: load never saves an unreadable file.
			unreadable = false;
			LOGGER.warn("[pale-staff] {} is being written over by a setting changed on purpose; what it held is in {}.bad", PATH, PATH.getFileName());
		}
		try {
			Files.createDirectories(PATH.getParent());
			// Written beside the real file and moved over it whole: opening the real file to write
			// empties it first, and a game stopped mid-write leaves a torn file read back as defaults.
			Path tmp = PATH.resolveSibling(PATH.getFileName() + ".tmp");
			Files.writeString(tmp, GSON.toJson(this));
			try {
				Files.move(tmp, PATH, StandardCopyOption.REPLACE_EXISTING, StandardCopyOption.ATOMIC_MOVE);
			} catch (AtomicMoveNotSupportedException e) {
				Files.move(tmp, PATH, StandardCopyOption.REPLACE_EXISTING);
			}
		} catch (IOException e) {
			LOGGER.error("Failed to write {}", PATH, e);
		}
	}
}
